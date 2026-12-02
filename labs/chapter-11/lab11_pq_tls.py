"""Chapter 11, Lab 11.3: post-quantum key exchange on the live internet.

Part A  asks a Cloudflare test page which key exchange this computer's Python client negotiated.
        The page https://pq.cloudflareresearch.com/cdn-cgi/trace returns a line 'kex=...'. A value
        that contains MLKEM means the session key was agreed with a post-quantum algorithm.
        A browser can be checked at https://radar.cloudflare.com/post-quantum without any code.
Part B  reads the port list of the Open Quantum Safe test server, which offers one port for every
        combination of signature and key-exchange algorithm, and prints the ports that pair the
        hybrid X25519MLKEM768 and the pure ML-KEM key exchanges with classical and ML-DSA certificates.
Part C  runs only where the OpenSSL command-line tool is version 3.5 or later. It connects to the
        Cloudflare page and to one Open Quantum Safe port, asking for X25519MLKEM768, and reports the
        group and the signature type that the server chose. On an older OpenSSL it reports the
        classical handshake instead and says why.

The Open Quantum Safe server is a best-effort test facility, not a production service; its ports
change, which is why Part B reads the list each time. Part C was written against the OpenSSL
documentation and could not be exercised with OpenSSL 3.5 in the environment used to check the
other labs (see LAB_HEALTH.md); the raw lines it parsed are saved so that a reader can check them.

Requires:  Python standard library only; Part C needs the openssl command.
Usage:     python lab11_pq_tls.py [results.json] [--offline]
"""
import datetime as dt, json, re, shutil, ssl, subprocess, sys, urllib.request

args = [a for a in sys.argv[1:] if not a.startswith("--")]
OUT = args[0] if args else "lab11_pq_tls_results.json"
TRACE = "https://pq.cloudflareresearch.com/cdn-cgi/trace"
PORTS = "https://test.openquantumsafe.org/assignments.json"
OQS_HOST = "test.openquantumsafe.org"
GROUP = "X25519MLKEM768"

def is_post_quantum(name):
    return bool(name) and "MLKEM" in name.upper().replace("-", "").replace("_", "")

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "book-lab"})
    return urllib.request.urlopen(req, timeout=30).read().decode()

res = {"checked": dt.date.today().isoformat(), "python": sys.version.split()[0], "python_tls_library": ssl.OPENSSL_VERSION}
if "--offline" in sys.argv:
    res["offline"] = True
    json.dump(res, open(OUT, "w"), indent=1); print("offline: nothing contacted"); sys.exit(0)

# ---------------------------------------------------------------- Part A
try:
    trace = dict(line.split("=", 1) for line in get(TRACE).splitlines() if "=" in line)
    res["cloudflare_trace"] = {"tls": trace.get("tls"), "kex": trace.get("kex"), "http": trace.get("http"),
                               "post_quantum": is_post_quantum(trace.get("kex"))}
    print(f"Part A  Python client -> Cloudflare: {trace.get('tls')}, key exchange {trace.get('kex')}"
          f" ({'post-quantum' if res['cloudflare_trace']['post_quantum'] else 'classical only'})")
except Exception as e:
    res["cloudflare_trace"] = {"error": str(e)}; print("Part A failed:", e)

# ---------------------------------------------------------------- Part B
try:
    table = json.loads(get(PORTS))
    want_sigs = ["ecdsap256", "rsa3072", "mldsa44", "mldsa65", "mldsa87"]
    want_kex = [GROUP, "mlkem512", "mlkem768", "mlkem1024"]
    grid = {s: {k: table[s].get(k) for k in want_kex} for s in want_sigs if s in table}
    res["oqs_test_server"] = {"signature_algorithms": len(table), "combinations": sum(len(v) for v in table.values()),
                              "selected_ports": grid}
    print(f"Part B  Open Quantum Safe test server: {len(table)} signature algorithms, {res['oqs_test_server']['combinations']} port assignments")
    print("        signature     " + "".join(f"{k:>16s}" for k in want_kex))
    for s, row in grid.items():
        print(f"        {s:<14s}" + "".join(f"{str(row[k] or '-'):>16s}" for k in want_kex))
except Exception as e:
    table = {}; res["oqs_test_server"] = {"error": str(e)}; print("Part B failed:", e)

# ---------------------------------------------------------------- Part C
def openssl_version():
    exe = shutil.which("openssl")
    if not exe:
        return None, None
    text = subprocess.run([exe, "version"], capture_output=True, text=True).stdout.strip()
    m = re.search(r"OpenSSL (\d+)\.(\d+)", text)
    return text, (int(m.group(1)), int(m.group(2))) if m else None

def handshake(host, port, group=None, verify=True):
    cmd = ["openssl", "s_client", "-connect", f"{host}:{port}", "-servername", host, "-brief"]
    if group:
        cmd += ["-groups", group]
    try:
        p = subprocess.run(cmd, input="", capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired:
        return {"error": "timeout"}
    text = p.stdout + p.stderr
    keep = [l.strip() for l in text.splitlines() if re.search(r"group|Temp Key|signature type|Protocol version|Ciphersuite|Verification|error", l, re.I)]
    found = re.search(r"(?:Negotiated TLS1\.3 group|Server Temp Key):\s*([A-Za-z0-9_\-]+)", text)
    sig = re.search(r"(?:Peer signature type|Signature type):\s*([A-Za-z0-9_\-]+)", text)
    grp = found.group(1) if found else None
    return {"group": grp, "post_quantum": is_post_quantum(grp), "signature_type": sig.group(1) if sig else None, "lines": keep[:12]}

text, ver = openssl_version()
res["openssl_command"] = text
if ver is None:
    print("Part C  skipped: the openssl command was not found")
else:
    modern = ver >= (3, 5)
    res["openssl_supports_ml_kem"] = modern
    print(f"Part C  {text}: " + ("asking for X25519MLKEM768" if modern else "older than 3.5, so only the classical handshake can be shown"))
    res["handshake_cloudflare"] = handshake("pq.cloudflareresearch.com", 443, GROUP if modern else None)
    print("        Cloudflare:", res["handshake_cloudflare"].get("group"), "| signature", res["handshake_cloudflare"].get("signature_type"))
    port = (table.get("mldsa44") or {}).get(GROUP)
    if modern and port:
        res["handshake_oqs"] = dict(handshake(OQS_HOST, port, GROUP), port=port, certificate="mldsa44")
        print(f"        Open Quantum Safe port {port}:", res["handshake_oqs"].get("group"), "| signature", res["handshake_oqs"].get("signature_type"))

json.dump(res, open(OUT, "w"), indent=1)
print("written", OUT)
