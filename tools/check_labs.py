"""Lab health check: run every lab and compare its headline numbers with the book.

Each check runs one lab script in its own folder, with a time limit, then reads
the JSON the lab wrote and compares selected values with those printed in the
book. The result is written to LAB_HEALTH.md at the top of the repository:
the date, the Python and package versions used, and a pass or fail line for
every lab. A scheduled workflow (.github/workflows/lab-health.yml) runs it
each month twice: once with the pinned versions in requirements.txt, which
should always pass, and once with the newest versions of every package, which
gives early warning that a platform or library change has broken a lab.

Usage:  python tools/check_labs.py [--tier fast|full|extra] [--out LAB_HEALTH.md]
  fast  the models and tools that run in seconds (every push)
  full  every lab, including the noisy quantum simulations (monthly)
  extra the five labs that need requirements-extra.txt (Labs 3.6, 7.5, 7.6, 8.4 and 11.3)
"""
import argparse, datetime as dt, importlib.metadata as md, json, os, platform, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L = os.path.join(ROOT, "labs")

def get(d, path):
    for k in path:
        d = d[k]
    return d

# (lab, script, args, tier, timeout s, results file, [(key path, expected, tolerance or None for equality)])
CHECKS = [
    ("Lab 2.1 AGI forecast", "chapter-02/agi_forecast.py", [], "fast", 300, "agi_forecast_results.json",
     [(("combined", "median"), 2031.6, 0.05), (("combined", "p10"), 2027.9, 0.05), (("combined", "p90"), 2073.2, 0.05)]),
    ("Lab 4.5 claim checker", "chapter-04/claim_checker.py", ["--no-log", "--today", "2026-12-01"], "fast", 60, "claim_checker_results.json",
     [(("results", 0, "verdict"), "Counts against Claim A for this task", None), (("results", 3, "verdict"), "Evidence for Claim C; robustness not yet shown", None)]),
    ("Lab 8.1 build roadmap", "chapter-08/roadmap.py", [], "fast", 300, "roadmap_results.json",
     [(("classical", "M4 ASI: far beyond the best humans", "median"), 2042.9, 0.05)]),
    ("Lab 9.1 singularity model", "chapter-09/singularity_model.py", [], "fast", 900, "singularity_results.json",
     [(("scenarios", "no quantum", "median"), 2058.4, 0.05), (("scenarios", "quantum, hypothesis", "median"), 2050.1, 0.05)]),
    ("Lab 11.1 post-quantum envelope", "chapter-11/lab11_pqc_model.py", [], "fast", 600, "lab11_results.json",
     [(("lab11_1", "sizes_bytes", "ML-KEM-768", "public_key"), 1184, None), (("lab11_1", "sizes_bytes", "ML-KEM-768", "ciphertext"), 1088, None)]),
    ("Lab 12.1 annual review", "chapter-12/review_example.py", [], "fast", 900, "review_example_results.json",
     [(("runs", "2026 defaults", "AGI", 1), 2031.6, 0.05), (("runs", "2026 defaults", "Human brain emulation", 1), 2062.9, 0.05)]),
    ("Lab 3.1 Bell pair and GHZ", "chapter-03/lab3_bell_ghz.py", [], "full", 1200, "lab3_results.json",
     [(("bell_transpiled_depth",), 8, None)]),
    ("Labs 3.3 and 3.4 CHSH and calibration", "chapter-03/lab3_extensions.py", [], "full", 1800, "lab3_extensions_results.json",
     [(("chsh", "fez", "S"), 2.674, 0.002), (("calibration", "cz_pairs"), 176, None)]),
    ("Lab 3.5 allowance planner (quick)", "chapter-03/lab3_planner.py", ["--quick"], "full", 2400, "lab3_planner_results_quick.json",
     [(("policies", "B2", "seconds_on_failed_circuits"), 0, 0.5)]),
    ("Labs 4.1 and 4.2 Grover", "chapter-04/lab4_grover.py", [], "full", 1800, "lab4_results.json",
     [(("scaling", 3, "fez"), 0.175, 0.002), (("scaling", 3, "fez_2q"), 517, None)]),
    ("Labs 4.3 and 4.4 Shor and Ising", "chapter-04/lab4_extensions.py", [], "full", 1800, "lab4_extensions_results.json",
     [(("shor15", "two_qubit_gates_fez"), 1257, None)]),
    ("Labs 5.1 and 5.2 quantum classifier", "chapter-05/lab5_qnn.py", [], "full", 2400, "lab5_results.json", []),
    ("Labs 5.3 and 5.4", "chapter-05/lab5_extensions.py", [], "full", 2400, "lab5_extensions_results.json", []),
    ("Labs 6.1 and 6.2 barren plateaus", "chapter-06/lab6_barren_plateau.py", [], "full", 2400, "lab6_results.json", []),
    ("Labs 6.3 to 6.5", "chapter-06/lab6_extensions.py", [], "full", 2400, "lab6_extensions_results.json", []),
    ("Labs 7.1 and 7.2 AI for quantum", "chapter-07/lab7_ai_for_quantum.py", [], "full", 2400, "lab7_results.json", []),
    ("Labs 7.3 and 7.4", "chapter-07/lab7_extensions.py", [], "full", 2400, "lab7_extensions_results.json", []),
    ("Labs 8.2 and 8.3", "chapter-08/roadmap_extensions.py", [], "full", 1200, "roadmap_extensions_results.json", []),
    ("Labs 9.2 and 9.3", "chapter-09/singularity_extensions.py", [], "full", 1800, "singularity_extensions_results.json", []),
    ("Labs 10.1 to 10.3 brain", "chapter-10/lab10_brain.py", [], "full", 2400, "lab10_results.json",
     [(("timeline", "human_emulation", 1), 2062.9, 0.05)]),
    ("Lab 3.6 second vendor's noise (extra packages)", "chapter-03/lab3_second_vendor.py", [], "extra", 1200, "lab3_second_vendor_results.json",
     [(("qubits_on_device",), 105, None), (("ghz", 0, "p_correct"), 0.986, 0.01), (("ghz", 10, "p_correct"), 0.844, 0.01)]),
    ("Lab 7.5 surface code (extra packages)", "chapter-07/lab7_surface_code.py", [], "extra", 2400, "lab7_surface_code_results.json",
     [(("points", 0, "physical_qubits"), 17, None), (("suppression", 0, "lambda_3_to_5"), 8.92, 0.05), (("suppression", 3, "lambda_3_to_5"), 1.80, 0.02)]),
    ("Lab 7.6 resource estimate (extra packages)", "chapter-07/lab7_resource_estimate.py", [], "extra", 600, "lab7_resource_estimate_results.json",
     [(("rows", 4, "fewest_qubits", "physical_qubits"), 2011430, None), (("rows", 5, "fewest_qubits", "physical_qubits"), 238530, None)]),
    ("Lab 8.4 data centres (extra packages; dated copy of the table)", "chapter-08/lab8_data_centres.py", [], "extra", 120, "lab8_data_centres_results.json",
     [(("sites_with_current_compute",), 81, None), (("all_sites", "power_mw"), 16285.03, 0.1)]),
    ("Lab 11.3 post-quantum TLS (offline: the script starts; no server is contacted)", "chapter-11/lab11_pq_tls.py", ["--offline"], "extra", 60, "lab11_pq_tls_results.json",
     [(("offline",), True, None)]),

]


def run(check):
    name, script, args, tier, limit, out, tests = check
    folder = os.path.join(L, os.path.dirname(script))
    t0 = time.time()
    try:
        p = subprocess.run([sys.executable, os.path.basename(script)] + args, cwd=folder, capture_output=True, text=True, timeout=limit)
        if p.returncode != 0:
            return "fail", time.time() - t0, "error: " + (p.stderr.strip().splitlines() or ["no message"])[-1][:160]
    except subprocess.TimeoutExpired:
        return "fail", time.time() - t0, f"did not finish within {limit} s"
    try:
        d = json.load(open(os.path.join(folder, out)))
    except Exception as e:
        return "fail", time.time() - t0, f"no results file ({e.__class__.__name__})"
    notes = []
    for path, exp, tol in tests:
        try:
            v = get(d, path)
        except Exception:
            notes.append(f"{'/'.join(map(str, path))}: missing"); continue
        ok = (v == exp) if tol is None else (isinstance(v, (int, float)) and abs(v - exp) <= tol)
        if not ok:
            notes.append(f"{'/'.join(map(str, path))} = {v}, book says {exp}")
    return ("pass" if not notes else "changed"), time.time() - t0, "; ".join(notes) or "matches the book"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tier", choices=["fast", "full", "extra"], default="fast")
    ap.add_argument("--out", default=os.path.join(ROOT, "LAB_HEALTH.md"))
    a = ap.parse_args()
    sel = [c for c in CHECKS if (a.tier == "extra" and c[3] == "extra") or (a.tier == "full" and c[3] != "extra") or (a.tier == "fast" and c[3] == "fast")]
    vers = []
    for pkg in (("stim", "pymatching", "qdk", "cirq-core", "cirq-google", "qsimcirq", "pandas") if a.tier == "extra" else
                ("qiskit", "qiskit-aer", "qiskit-ibm-runtime", "numpy", "scipy", "scikit-learn", "cryptography", "matplotlib")):
        try: vers.append(f"{pkg} {md.version(pkg)}")
        except md.PackageNotFoundError: vers.append(f"{pkg} not installed")
    lines = [f"# Lab health, {dt.date.today().isoformat()} ({a.tier} check)", "",
             f"Python {platform.python_version()}; " + "; ".join(vers) + ".", "",
             "pass: the lab ran and its headline numbers match the book. changed: the lab ran but a number differs from the book,",
             "usually because a library changed its defaults; the book's conclusions should be rechecked. fail: the lab did not run.", "",
             "| Lab | Status | Time (s) | Notes |", "|---|---|---|---|"]
    bad = 0
    for c in sel:
        st, t, note = run(c); bad += st != "pass"
        lines.append(f"| {c[0]} | {st} | {t:.0f} | {note} |")
        print(f"{c[0]:42s} {st:8s} {t:6.0f}s  {note}")
    if a.tier == "extra":
        lines += ["", "Lab 11.3 contacts public test servers, so the check above only confirms that the script starts.",
                  "Its Parts A and B were run by hand on 2 December 2026. Part C needs the OpenSSL command-line tool,",
                  "version 3.5 or later, and has not been exercised with that version: the checking environment had OpenSSL 3.0.13,",
                  "on which Part C reported the classical handshake as designed."]
    open(a.out, "w").write("\n".join(lines) + "\n")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
