"""Build the manuscript: pandoc -> docx, table post-processing, optional PDF.

Usage: python3 build.py SOURCE.md OUT.docx [--pdf]

Tables are set in a 9 pt "TableText" paragraph style (Springer sets tables
smaller than the running text). Column widths come from the dash counts of
each pipe-table separator line, which fit_tables() sizes for the Springer
text block (115 mm, 6519 twips).
"""
import re
import subprocess
import sys
import zipfile
import shutil
import os

REF = "/root/w/src/reference_slim.docx"
TEXT_TWIPS = 6519
CHAR_TWIPS = 90      # generous average character width at 9 pt
PAD_TWIPS = 216 + 80  # cell margins plus slack


def fit_tables(md: str) -> str:
    lines = md.split("\n")
    i = 0
    while i < len(lines):
        if (lines[i].startswith("|") and i + 1 < len(lines)
                and re.match(r"^\|[\s:\-|]+\|\s*$", lines[i + 1])):
            j = i
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            rows = [[c.strip() for c in r.strip().strip("|").split("|")]
                    for k, r in enumerate(lines[i:j]) if k != 1]
            n = len(rows[0])
            req, want = [], []
            for c in range(n):
                cells = [re.sub(r"[*`\\]|\^|~", "", re.sub(r"\{\.mark\}|[\[\]]", "", r[c])) if c < len(r) else ""
                         for r in rows]
                lw = max((len(w) for x in cells for w in x.split()), default=3)
                req.append((lw * CHAR_TWIPS + PAD_TWIPS) / TEXT_TWIPS * 100)
                longest = max(len(x) for x in cells)
                want.append(min((longest * CHAR_TWIPS + PAD_TWIPS) / TEXT_TWIPS * 100, 100))
            extra = 100 - sum(req)
            gap = [max(0.0, w - r) for w, r in zip(want, req)]
            g = sum(gap)
            des = [r + (extra * x / g if g and extra > 0 else 0) for r, x in zip(req, gap)]
            if sum(req) > 100:
                print("WARNING table wider than text block:", rows[0][:3], round(sum(req)))
            des = [max(4, round(d)) for d in des]
            aligns = [s.strip() for s in lines[i + 1].strip().strip("|").split("|")]
            seps = []
            for d, a in zip(des, aligns):
                s = "-" * d
                if a.startswith(":"):
                    s = ":" + s[1:]
                if a.endswith(":") and len(a) > 1:
                    s = s[:-1] + ":"
                seps.append(s)
            lines[i + 1] = "|" + "|".join(seps) + "|"
            i = j
        else:
            i += 1
    return "\n".join(lines)


TABLE_STYLE = (
    '<w:style w:customStyle="1" w:styleId="TableText" w:type="paragraph">'
    '<w:name w:val="Table Text"/><w:basedOn w:val="Compact"/><w:qFormat/>'
    '<w:pPr><w:spacing w:after="20" w:before="20" w:line="240" w:lineRule="auto"/></w:pPr>'
    '<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/>'
    '<w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr></w:style>'
)


def postprocess(docx: str) -> None:
    tmp = docx + ".tmp"
    with zipfile.ZipFile(docx) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "word/document.xml":
                x = data.decode("utf8")

                def fix(m):
                    t = m.group(0)
                    t = re.sub(r'<w:pStyle w:val="(Compact|BodyText|FirstParagraph)" ?/>',
                               '<w:pStyle w:val="TableText" />', t)
                    return t
                x = re.sub(r"<w:tbl>.*?</w:tbl>", fix, x, flags=re.S)
                data = x.encode("utf8")
            elif item.filename == "word/styles.xml":
                x = data.decode("utf8")
                if 'w:styleId="TableText"' not in x:
                    x = x.replace("</w:styles>", TABLE_STYLE + "</w:styles>")
                data = x.encode("utf8")
            zout.writestr(item, data)
    shutil.move(tmp, docx)


def build(src: str, out: str, pdf: bool) -> None:
    md = fit_tables(open(src, encoding="utf8").read())
    tmp_md = out + ".src.md"
    open(tmp_md, "w", encoding="utf8").write(md)
    subprocess.run(["pandoc", tmp_md, "-o", out, f"--reference-doc={REF}",
                    "--resource-path=/root/w"], check=True)
    os.remove(tmp_md)
    postprocess(out)
    if pdf:
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir",
                        os.path.dirname(os.path.abspath(out)), out],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2], "--pdf" in sys.argv)
