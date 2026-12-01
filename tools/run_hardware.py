"""Run the book's five hardware experiments on an IBM processor as one batched job.

The book reports each lab under the noise model of a real processor and leaves a
marked place for the result on the processor itself. This script runs all five
on one IBM Quantum processor in a single job, as Lab 3.5 recommends, and writes
the numbers each marked place asks for:

  Lab 3.1   Bell pair, 4,000 shots: counts of 00, 01, 10 and 11
  Lab 4.1   Grover search on three qubits for 101, two iterations, 4,000 shots
  Lab 5.1   the trained classifier on the 200 test points, 1,000 shots each
  Lab 7.1   400 training circuits at 1,000 shots; 100 test random circuits, a GHZ
            circuit and 16 readout-calibration circuits at 4,000 shots; the learned
            correction is trained on the processor's own results
Each experiment is transpiled at the optimisation level its lab uses. A rehearsal
on the IBM Fez noise model (--backend fake) reproduces the lab results in about
a minute and estimates about five minutes of processor time.
  Lab 10.2  the quantum neuron for four inputs (16 patterns) and eight inputs
            (50 patterns), 1,000 shots each

Before anything is submitted the script estimates the processor time with the
model of Lab 3.5 and stops unless --yes is given. With the default settings
the estimate is about five minutes, within the ten-minute monthly allowance of
the IBM Quantum Open Plan; check your own remaining allowance first.

Requirements: an IBM Quantum account saved once with
    QiskitRuntimeService.save_account(channel="ibm_quantum_platform", token=..., instance=...)
(see Lab 3.1). The token is never read or printed by this script.

Usage:
    python tools/run_hardware.py --backend fake          # rehearsal on the IBM Fez snapshot, no account needed
    python tools/run_hardware.py                         # estimate only, least busy processor
    python tools/run_hardware.py --backend ibm_fez --yes # submit
Writes hardware_results.json and hardware_results.md at the top of the repository.
"""
import argparse, datetime as dt, importlib.util, json, math, os, sys, warnings
import numpy as np
warnings.filterwarnings("ignore")
from qiskit import QuantumCircuit
from qiskit.circuit.library import DiagonalGate
from qiskit.transpiler import generate_preset_pass_manager
from qiskit_ibm_runtime import SamplerV2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L = os.path.join(ROOT, "labs")
OVERHEAD_S = 2.0          # assumed per-job overhead, as in Lab 3.5; replace with your measured value


def load(rel, name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(L, rel))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def counts_of(pub_result):
    return pub_result.join_data().get_counts()


def neuron_circuit(i_vec, w_vec):                         # as in labs/chapter-10/lab10_brain.py
    n = int(np.log2(len(i_vec)))
    qc = QuantumCircuit(n + 1, 1)
    qc.h(range(n))
    qc.append(DiagonalGate([complex(s) for s in i_vec]), list(range(n)))
    qc.append(DiagonalGate([complex(s) for s in w_vec]), list(range(n)))
    qc.h(range(n)); qc.x(range(n))
    qc.mcx(list(range(n)), n)
    qc.measure(n, 0)
    return qc


def neuron_inputs(n):                                     # the same patterns as Lab 10.2
    m = 2 ** n
    w = np.array([1, -1] * (m // 2))
    allin = [np.array([1 - 2 * ((k >> j) & 1) for j in range(m)]) for k in range(2 ** m)]
    if n == 3:
        sel = np.random.default_rng(3).choice(len(allin), 48, replace=False)
        allin = [allin[k] for k in sel] + [w, -w]
    return w, allin


def build():
    """Return a list of (label, circuit, shots) and the context needed to analyse the results."""
    jobs, ctx = [], {}
    L3 = load("chapter-03/lab3_bell_ghz.py", "l3")
    b = L3.bell()
    if not any(i.operation.name == "measure" for i in b.data): b.measure_all()
    jobs.append(("lab3_1_bell", b, 4000))
    L4 = load("chapter-04/lab4_grover.py", "l4")
    jobs.append(("lab4_1_grover", L4.grover(3, "101", 2), 4000))
    L5 = load("chapter-05/lab5_qnn.py", "l5")
    th = np.array(json.load(open(os.path.join(L, "chapter-05", "lab5_results.json")))["theta"])
    ctx["lab5"] = (L5, th)
    for i, x in enumerate(L5.Xte):
        jobs.append((f"lab5_1_point_{i}", L5.vqc_qiskit(x, th), 1000))
    L7 = load("chapter-07/lab7_ai_for_quantum.py", "l7")
    ctx["lab7"] = L7
    train = [L7.random_circuit() for _ in range(400)]; test = [L7.random_circuit() for _ in range(100)]
    cal = []
    for bb in range(L7.D):
        qc = QuantumCircuit(L7.N)
        for q in range(L7.N):
            if (bb >> q) & 1: qc.x(q)
        cal.append(qc)
    ctx["lab7_sets"] = {"train": train, "test": test, "ghz": [L7.ghz()], "cal": cal}
    for name, cs in ctx["lab7_sets"].items():
        sh = 1000 if name == "train" else 4000          # test, GHZ and calibration at 4,000 shots: at 1,000 the
        for i, qc in enumerate(cs):                      # sampling noise alone is as large as the effect measured
            m = qc.copy(); m.measure_all(); jobs.append((f"lab7_1_{name}_{i}", m, sh))
    for n in (2, 3):
        w, allin = neuron_inputs(n)
        ctx[f"lab10_{n}"] = (w, allin)
        for i, iv in enumerate(allin):
            jobs.append((f"lab10_2_n{n}_{i}", neuron_circuit(iv, w), 1000))
    return jobs, ctx


def analyse(labels, counts, ctx):
    out = {}
    c = counts[labels.index("lab3_1_bell")]; tot = sum(c.values())
    out["lab3_1"] = {"shots": tot, "counts": {k: c.get(k, 0) for k in ("00", "01", "10", "11")},
                     "error_fraction": (c.get("01", 0) + c.get("10", 0)) / tot}
    c = counts[labels.index("lab4_1_grover")]; tot = sum(c.values())
    out["lab4_1"] = {"shots": tot, "p_101": c.get("101", 0) / tot}
    L5, th = ctx["lab5"]
    exp = []
    for i in range(len(L5.Xte)):
        c = counts[labels.index(f"lab5_1_point_{i}")]; t = sum(c.values())
        exp.append((c.get("0", 0) - c.get("1", 0)) / t)
    out["lab5_1"] = {"shots_per_point": 1000, "test_points": len(L5.Xte),
                     "test_accuracy": float(np.mean((np.array(exp) < 0) == L5.yte))}
    L7 = ctx["lab7"]; S = ctx["lab7_sets"]
    def dist(name):
        rows = []
        for i in range(len(S[name])):
            c = counts[labels.index(f"lab7_1_{name}_{i}")]; t = sum(c.values()); p = np.zeros(L7.D)
            for k, v in c.items(): p[int(k.replace(" ", ""), 2)] += v / t
            rows.append(p)
        return np.array(rows)
    N_tr, N_te, N_g, A = dist("train"), dist("test"), dist("ghz"), dist("cal").T
    P_tr = np.array([L7.probs_ideal(q) for q in S["train"]]); P_te = np.array([L7.probs_ideal(q) for q in S["test"]])
    P_g = np.array([L7.probs_ideal(q) for q in S["ghz"]])
    Ainv = np.linalg.pinv(A)
    def ro(p):
        x = np.clip(p @ Ainv.T, 0, None); return x / x.sum(axis=-1, keepdims=True)
    from sklearn.neural_network import MLPRegressor
    model = MLPRegressor(hidden_layer_sizes=(64,), max_iter=5000, random_state=L7.SEED, alpha=1e-3, learning_rate_init=1e-3, tol=1e-7)
    model.fit(N_tr, P_tr - N_tr)
    def ml(p):
        x = np.clip(p + model.predict(p), 0, None); return x / x.sum(axis=-1, keepdims=True)
    out["lab7_1"] = {"shots_training": 1000, "shots_test": 4000, "training_circuits": len(S["train"]), "test_circuits": len(S["test"])}
    for name, Pn, Pi in (("random_test", N_te, P_te), ("ghz", N_g, P_g)):
        out["lab7_1"][name] = {"raw": float(L7.tvd(Pn, Pi).mean()), "readout": float(L7.tvd(ro(Pn), Pi).mean()),
                               "ml": float(L7.tvd(ml(Pn), Pi).mean())}
    for n in (2, 3):
        w, allin = ctx[f"lab10_{n}"]; m = 2 ** n
        ideal = np.array([float((iv @ w / m) ** 2) for iv in allin])
        meas = []
        for i in range(len(allin)):
            c = counts[labels.index(f"lab10_2_n{n}_{i}")]; meas.append(c.get("1", 0) / sum(c.values()))
        meas = np.array(meas)
        out[f"lab10_2_{m}_inputs"] = {"patterns": len(allin), "correct_firing_decisions": int(np.sum((meas > 0.5) == (ideal > 0.5))),
                                      "mean_output_when_match": float(meas[ideal > 0.99].mean())}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default=None, help="processor name, or 'fake' for a local rehearsal on the IBM Fez snapshot")
    ap.add_argument("--yes", action="store_true", help="submit the job after showing the estimate")
    a = ap.parse_args()
    if a.backend == "fake":
        from qiskit_ibm_runtime.fake_provider import FakeFez
        backend = FakeFez(); real = False
    else:
        from qiskit_ibm_runtime import QiskitRuntimeService
        service = QiskitRuntimeService()
        backend = service.backend(a.backend) if a.backend else service.least_busy(operational=True, simulator=False)
        real = True
    jobs, ctx = build()
    # IBM's sampler runs every circuit in a job with the same number of shots, so a
    # 4,000-shot experiment is sent as four copies of 1,000 shots and the counts are merged.
    expanded = []
    for label, qc, s in jobs:
        for r in range(s // 1000): expanded.append((label, qc, 1000))
    jobs = expanded
    # each experiment is transpiled at the optimisation level its lab uses
    level = lambda label: 3 if label.startswith(("lab4_", "lab10_")) else 1
    pms = {k: generate_preset_pass_manager(optimization_level=k, backend=backend, seed_transpiler=2026) for k in (1, 3)}
    isa = [pms[level(l)].run(c) for l, c, _ in jobs]
    rep = getattr(backend.configuration(), "default_rep_delay", 250e-6) if hasattr(backend, "configuration") else 250e-6
    est = OVERHEAD_S + sum(s * (q.estimate_duration(backend.target, unit="s") + rep) for (_, _, s), q in zip(jobs, isa))
    shots = sum(s for _, _, s in jobs)
    print(f"Processor: {backend.name}. Circuits: {len(jobs)}. Shots: {shots:,}.")
    print(f"Estimated processor time (model of Lab 3.5): {est:.0f} seconds.")
    if real and not a.yes:
        print("Nothing submitted. Check your remaining allowance, then rerun with --yes."); return
    if real:
        sampler = SamplerV2(mode=backend)
        job = sampler.run(list(isa), shots=1000)
        print("Submitted job", job.job_id(), "- waiting for results")
        res = job.result(); raw = [counts_of(r_) for r_ in res]; job_id = job.job_id()
    else:                                   # rehearsal: the Aer simulator with the snapshot's noise model, as in the labs
        from qiskit_aer import AerSimulator
        sim = AerSimulator.from_backend(backend, seed_simulator=2026)
        rr = sim.run(list(isa), shots=1000).result(); raw = [rr.get_counts(i) for i in range(len(isa))]; job = None; job_id = "rehearsal"
    merged, labels = {}, []
    for (label, _, _), c in zip(jobs, raw):
        if label not in merged: merged[label] = {}; labels.append(label)
        for k, v in c.items(): merged[label][k] = merged[label].get(k, 0) + v
    counts = [merged[l] for l in labels]
    used = None
    try: used = job.usage() if job else None
    except Exception:
        try: used = job.metrics()["usage"]["quantum_seconds"] if job else None
        except Exception: pass
    out = {"processor": backend.name, "real_hardware": real, "date": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"),
           "job_id": job_id, "processor_seconds_used": used, "estimated_seconds": est, "total_shots": shots}
    out.update(analyse(labels, counts, ctx))
    json.dump(out, open(os.path.join(ROOT, "hardware_results.json"), "w"), indent=1)
    r = out; where = f"{r['processor']}, {r['date'][:10]}"
    lines = [f"# Hardware results ({'real processor' if real else 'REHEARSAL on a noise model, not for the book'})", "",
             f"Job {r['job_id']} on {where}; processor time used: {r['processor_seconds_used']} s (estimated {est:.0f} s); {shots:,} shots in all.", "",
             f"Lab 3.1: on {where}, 4,000 shots gave 00 {r['lab3_1']['counts']['00']}, 01 {r['lab3_1']['counts']['01']}, 10 {r['lab3_1']['counts']['10']} and 11 {r['lab3_1']['counts']['11']}; the impossible outcomes made up {100 * r['lab3_1']['error_fraction']:.1f}% of shots.", "",
             f"Lab 4.1: on {where}, two iterations found 101 with probability {r['lab4_1']['p_101']:.3f} in 4,000 shots. (The IQM Resonance run is separate.)", "",
             f"Lab 5.1: on {where}, with 1,000 shots per point, the trained classifier reached a test accuracy of {r['lab5_1']['test_accuracy']:.3f} on the 200 test points.", "",
             f"Lab 7.1: on {where}, with the correction trained on 400 circuits at 1,000 shots and tested at 4,000 shots, the mean distance for unseen random circuits was {r['lab7_1']['random_test']['raw']:.3f} without correction, {r['lab7_1']['random_test']['readout']:.3f} after readout calibration and {r['lab7_1']['random_test']['ml']:.3f} after the learned correction; for the GHZ circuit it was {r['lab7_1']['ghz']['raw']:.3f}, {r['lab7_1']['ghz']['readout']:.3f} and {r['lab7_1']['ghz']['ml']:.3f}.", "",
             f"Lab 10.2: on {where}, the neuron gave an output of {r['lab10_2_4_inputs']['mean_output_when_match']:.3f} for the matching input with four inputs and {r['lab10_2_8_inputs']['mean_output_when_match']:.3f} with eight, and made {r['lab10_2_4_inputs']['correct_firing_decisions']} of 16 and {r['lab10_2_8_inputs']['correct_firing_decisions']} of 50 firing decisions correctly."]
    open(os.path.join(ROOT, "hardware_results.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
