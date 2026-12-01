"""Lab 12.1: the annual review in one command.

Once a year the reader:
  1. records the position of each watchlist indicator in indicators.json
     (copy indicators_template.json the first time);
  2. changes, with a stated reason, any model input in review_inputs.json that
     the year's evidence has moved;
  3. runs this script.

The script reruns the three models of Table 12.2 with the same random seeds as
the labs: the AGI forecast of Lab 2.1, the singularity model of Lab 9.1 (with
and without the quantum hypothesis) and the brain-emulation timeline of
Lab 10.3. It compares the new estimates with the previous review, summarises
the indicators and the evidence log kept by the claim checker of Lab 4.5, and
writes a dated one-page report, review_YYYY-MM-DD.md, adding the year's
estimates to review_history.json.

With the default inputs the script reproduces Table 12.2.

Usage:  python annual_review.py [--inputs review_inputs.json] [--indicators indicators.json]
                                [--log ../chapter-04/evidence_log.csv] [--quick] [--dry-run]
"""
import argparse, csv, importlib.util, json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LABS = os.path.dirname(HERE)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def q3(a):
    a = np.asarray(a); a = a[~np.isnan(a)]
    return [round(float(x), 1) for x in np.percentile(a, [10, 50, 90])]


def agi_forecast(p, n):
    m = load(os.path.join(LABS, "chapter-02", "agi_forecast.py"), "agi_review")
    for k, v in p.items():
        setattr(m, k, tuple(v) if isinstance(v, list) else v)
    m.N = n; m.RNG = np.random.default_rng(2026)
    s = {"survey": m.survey(), "compute": m.compute(), "horizon": m.horizon()}
    pick = m.RNG.choice(list(s), size=n, p=[m.WEIGHTS[k] for k in s])
    out = np.empty(n)
    for k in s:
        out[pick == k] = s[k][pick == k]
    return m, out


def singularity(p, agi_params, n):
    S = load(os.path.join(LABS, "chapter-09", "singularity_model.py"), "sing_review")
    for k, v in p.items():
        setattr(S, k, tuple(v) if isinstance(v, list) else v)
    S.N = n; S.RNG = np.random.default_rng(9)
    _, agi = agi_forecast(agi_params, n)
    sigma = np.log(S.R_P90_RATIO) / 1.2815515655446004
    r = S.RNG.lognormal(np.log(S.R_MEDIAN), sigma, n)
    alpha = S.RNG.uniform(*S.ALPHA, n)
    ftqc = S.RNG.uniform(*S.FTQC_YEAR, n)
    return {"no quantum": S.simulate(0.0, agi, r, alpha, ftqc), "quantum hypothesis": S.simulate(1.0, agi, r, alpha, ftqc)}


def brain(p, n=100_000):
    rng = np.random.default_rng(10)
    start, s0 = p["start_year"], p["start_synapses"]
    mouse = 10 ** rng.uniform(np.log10(5e10), np.log10(2e11), n)
    human = 10 ** rng.uniform(14, 15, n)
    t10 = rng.uniform(*p["years_per_tenfold"], n)
    lag = rng.uniform(*p["emulation_lag_years"], n)
    return start + t10 * np.log10(human / s0) + lag


def read_log(path):
    if not os.path.exists(path): return {}
    latest = {}
    for row in csv.DictReader(open(path)):
        latest[row["id"]] = row                      # the most recent check of each announcement counts
    tally = {}
    for r in latest.values():
        v = r["verdict"]
        kind = ("supports" if v.startswith("Evidence") else "counts against" if v.startswith("Counts against")
                else "narrow" if v.startswith("Narrow") else "not yet judgeable")
        tally.setdefault(r["claim"], {}).setdefault(kind, 0)
        tally[r["claim"]][kind] += 1
    return tally


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", default=os.path.join(HERE, "review_inputs.json"))
    ap.add_argument("--indicators", default=os.path.join(HERE, "indicators.json"))
    ap.add_argument("--log", default=os.path.join(LABS, "chapter-04", "evidence_log.csv"))
    ap.add_argument("--history", default=os.path.join(HERE, "review_history.json"))
    ap.add_argument("--quick", action="store_true", help="smaller samples; estimates differ slightly from the labs")
    ap.add_argument("--dry-run", action="store_true", help="print the report but do not write files")
    a = ap.parse_args()
    I = json.load(open(a.inputs)); date = I["review_date"]
    n_agi, n_sing = (40_000, 20_000) if a.quick else (200_000, 100_000)

    _, agi = agi_forecast(I["agi_lab_2_1"], n_agi)
    sing = singularity(I["singularity_lab_9_1"], I["agi_lab_2_1"], n_sing)
    emul = brain(I["brain_lab_10_3"])
    est = {"Artificial general intelligence (Lab 2.1)": q3(agi),
           "Singularity-type transition, no quantum acceleration (Lab 9.1)": q3(sing["no quantum"]),
           "Singularity-type transition, quantum hypothesis (Lab 9.1)": q3(sing["quantum hypothesis"]),
           "Validated human brain emulation (Lab 10.3)": q3(emul)}

    hist = json.load(open(a.history)) if os.path.exists(a.history) else []
    prev = hist[-1] if hist else None
    ind = json.load(open(a.indicators)) if os.path.exists(a.indicators) else json.load(open(os.path.join(HERE, "indicators_template.json")))
    tally = read_log(a.log)

    L = [f"# Annual review, {date}", "", "## Dated estimates (10%, median, 90%)", "",
         "| Estimate | 10% | Median | 90% | Median last review | Change (years) |", "|---|---|---|---|---|---|"]
    for k, (lo, med, hi) in est.items():
        pm = prev["estimates"][k][1] if prev and k in prev["estimates"] else None
        L.append(f"| {k} | {lo:.0f} | {med:.0f} | {hi:.0f} | {'' if pm is None else f'{pm:.0f}'} | {'' if pm is None else f'{med - pm:+.1f}'} |")
    L += ["", "## Inputs changed since the last review, with reasons", ""]
    changed = []
    if prev:
        for sec in ("agi_lab_2_1", "singularity_lab_9_1", "brain_lab_10_3"):
            for k, v in I[sec].items():
                if prev["inputs"].get(sec, {}).get(k) != v:
                    changed.append(f"- {sec}.{k}: {prev['inputs'][sec].get(k)} -> {v}. Reason: {I['reasons'].get(sec + '.' + k, 'NOT RECORDED')}")
    L += changed or ["- none (first review, or no input changed)"]
    L += ["", "## Watchlist", ""]
    crossed = [x for x in ind if x.get("crossed")]; moved = [x for x in ind if x.get("moved_towards") and not x.get("crossed")]
    blank = [x for x in ind if not x.get("position")]
    L.append(f"- Crossed their thresholds: {len(crossed)}" + (": " + "; ".join(x["indicator"] for x in crossed) if crossed else ""))
    L.append(f"- Moved materially towards their thresholds: {len(moved)}" + (": " + "; ".join(x["indicator"] for x in moved) if moved else ""))
    L.append(f"- Not yet recorded this year: {len(blank)} of {len(ind)}")
    L += ["", "## Evidence log (claim checker, Lab 4.5)", ""]
    if tally:
        for cl in sorted(tally):
            L.append(f"- Claim {cl}: " + ", ".join(f"{v} {k}" for k, v in sorted(tally[cl].items())))
    else:
        L.append("- no announcements logged yet")
    L += ["", "## Next year's thresholds", "", "- For each crossed indicator, write a new threshold further along in indicators.json."]
    report = "\n".join(L) + "\n"
    print(report)
    if not a.dry_run:
        open(os.path.join(HERE, f"review_{date}.md"), "w").write(report)
        hist = [h for h in hist if h["date"] != date] + [{"date": date, "estimates": est, "inputs": {k: I[k] for k in ("agi_lab_2_1", "singularity_lab_9_1", "brain_lab_10_3")}}]
        json.dump(hist, open(a.history, "w"), indent=1)


if __name__ == "__main__":
    main()
