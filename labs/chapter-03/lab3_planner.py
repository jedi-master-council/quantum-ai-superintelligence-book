"""Lab 3.5: planning a month of experiments within a free hardware allowance.

A reader has a list of circuits to run and a small allowance of processor
time. This lab compares three ways of spending it:

  B0  submit everything: every circuit as its own job, 4,000 shots each;
  B1  rule of thumb: drop circuits with more than 100 two-qubit gates after
      transpilation, batch the rest into one job, 4,000 shots each;
  B2  simulate first: predict each circuit's success probability with the
      noise model of the processor, drop circuits predicted to fall below the
      usefulness threshold (with a safety margin), batch the rest and give each
      only the shots needed for a standard error of 0.02 (at least 500).

Processor time is estimated with a simple model, stated in TIME_MODEL below:
  time = per-job overhead + shots x (circuit duration + repetition delay).
Circuit durations come from the IBM Fez snapshot's gate durations and the
repetition delay is the snapshot's default. The per-job overhead is an
assumption: replace it with the value measured from your own first runs
(Lab 3.1 records the time each job used).

No hardware is used. As a stand-in for a run on the day, every circuit is also
simulated under a 'drifted' copy of the noise model in which each gate and
readout error is multiplied by a random factor (median 1.3, spread about
x1.35), to mimic calibrations that are worse than the snapshot. The reader who
runs the selected circuits on hardware replaces the stand-in with real results.

Usage:  python lab3_planner.py [--quick] [--overhead SECONDS] [--allowance SECONDS]
Writes lab3_planner_results.json next to this file (lab3_planner_results_quick.json with --quick).
"""
import argparse, copy, json, math, os, warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)
import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import QFT
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime.fake_provider import FakeFez

SEED = 2026
THRESHOLD = 0.5          # a result counts as useful if the correct outcome has probability >= 0.5
MARGIN = 0.05            # B2 keeps a circuit only if predicted success >= THRESHOLD + MARGIN
TARGET_SE = 0.02         # B2 shot rule: standard error of the success probability
FIXED_SHOTS = 4000       # B0 and B1
MIN_SHOTS = 500          # B2 never uses fewer shots than this
GATE_LIMIT = 100         # B1 rule: maximum two-qubit gates after transpilation
TIME_MODEL = "time = overhead per job + shots x (circuit duration + repetition delay)"


# ---------------------------------------------------------------- the reader's month: 21 circuits
def ghz(n):
    qc = QuantumCircuit(n); qc.h(0)
    for i in range(n - 1): qc.cx(i, i + 1)
    qc.measure_all(); return qc, {"0" * n, "1" * n}

def bernstein_vazirani(n, secret_seed):
    s = "".join(np.random.default_rng(secret_seed).choice(["0", "1"], n))
    if "1" not in s: s = "1" + s[1:]
    qc = QuantumCircuit(n + 1, n); qc.x(n); qc.h(range(n + 1))
    for i, b in enumerate(reversed(s)):
        if b == "1": qc.cx(i, n)
    qc.h(range(n)); qc.measure(range(n), range(n)); return qc, {s}

def grover(n, marked):
    qc = QuantumCircuit(n); qc.h(range(n))
    k = max(1, int(round(math.pi / 4 * math.sqrt(2 ** n) - 0.5)))
    for _ in range(k):
        for i, b in enumerate(reversed(marked)):
            if b == "0": qc.x(i)
        qc.h(n - 1); qc.mcx(list(range(n - 1)), n - 1); qc.h(n - 1)
        for i, b in enumerate(reversed(marked)):
            if b == "0": qc.x(i)
        qc.h(range(n)); qc.x(range(n)); qc.h(n - 1); qc.mcx(list(range(n - 1)), n - 1); qc.h(n - 1); qc.x(range(n)); qc.h(range(n))
    qc.measure_all(); return qc, {marked}

def qft_round_trip(n, seed):
    s = "".join(np.random.default_rng(seed).choice(["0", "1"], n))
    qc = QuantumCircuit(n)
    for i, b in enumerate(reversed(s)):
        if b == "1": qc.x(i)
    qc.compose(QFT(n), inplace=True); qc.barrier(); qc.compose(QFT(n).inverse(), inplace=True)
    qc.measure_all(); return qc, {s}

def mirror(n, layers, seed):
    rng = np.random.default_rng(seed); qc = QuantumCircuit(n); half = QuantumCircuit(n)
    for _ in range(layers):
        for q in range(n): half.u(*rng.uniform(0, 2 * math.pi, 3), q)
        for q in range(layers % 2, n - 1, 2): half.cx(q, q + 1)
    qc.compose(half, inplace=True); qc.barrier(); qc.compose(half.inverse(), inplace=True)
    qc.measure_all(); return qc, {"0" * n}

def job_list():
    jobs = []
    for n in (3, 6, 10, 16): jobs.append((f"GHZ, {n} qubits", *ghz(n)))
    for n in (4, 8, 12): jobs.append((f"Bernstein-Vazirani, {n} bits", *bernstein_vazirani(n, n)))
    for n, m in ((3, "101"), (4, "1011"), (5, "10110")): jobs.append((f"Grover, {n} qubits", *grover(n, m)))
    for n in (4, 6, 8): jobs.append((f"QFT round trip, {n} qubits", *qft_round_trip(n, n)))
    for n, l in ((4, 2), (6, 4), (8, 6), (10, 8)):
        jobs.append((f"Mirror circuit, {n} qubits, {l} layers", *mirror(n, l, 100 * n + l)))
    jobs.append(("Bell pair", *ghz(2)))
    jobs.append(("Bernstein-Vazirani, 16 bits", *bernstein_vazirani(16, 16)))
    jobs.append(("GHZ, 12 qubits", *ghz(12)))
    jobs.append(("Mirror circuit, 12 qubits, 10 layers", *mirror(12, 10, 1210)))
    return jobs


# ---------------------------------------------------------------- noise models
def drifted(backend, seed):
    """Copy of the backend whose gate and readout errors are scaled by random factors (median 1.3)."""
    b = copy.deepcopy(backend); rng = np.random.default_rng(seed); t = b.target
    for name in sorted(t.operation_names):                 # sorted, so the drift is the same on every run
        items = t[name].items() if hasattr(t[name], "items") else []
        for qargs, props in sorted(items, key=lambda kv: (kv[0] is None, kv[0] or ())):
            if props is not None and getattr(props, "error", None) is not None:
                props.error = min(0.5, props.error * 1.3 * float(np.exp(rng.normal(0, 0.3))))
    return b

def success(counts, good):
    tot = sum(counts.values())
    return sum(v for k, v in counts.items() if k.replace(" ", "") in good) / tot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="fewer shots for a fast check")
    ap.add_argument("--overhead", type=float, default=2.0, help="assumed processor time per job, seconds")
    ap.add_argument("--allowance", type=float, default=600.0, help="allowance in seconds (600 s = 10 minutes)")
    a = ap.parse_args()
    sim_shots = 2000 if a.quick else 8000
    fez = FakeFez(); rep = fez.configuration().default_rep_delay
    sim = AerSimulator.from_backend(fez, seed_simulator=SEED)
    hw = AerSimulator.from_backend(drifted(fez, SEED), seed_simulator=SEED + 1)
    rows = []
    for name, qc, good in job_list():
        t = transpile(qc, fez, optimization_level=3, seed_transpiler=SEED)
        two_q = sum(v for k, v in t.count_ops().items() if k in ("cz", "ecr", "cx"))
        dur = t.estimate_duration(fez.target, unit="s")
        p_pred = success(sim.run(t, shots=sim_shots).result().get_counts(), good)
        p_hw = success(hw.run(t, shots=sim_shots).result().get_counts(), good)
        rows.append(dict(name=name, qubits=qc.num_qubits, two_qubit_gates=int(two_q), duration_s=dur,
                         p_random=len(good) / 2 ** len(next(iter(good))), p_predicted=p_pred, p_on_the_day=p_hw))
        print(f"{name:40s} 2q={two_q:4d}  pred={p_pred:.3f}  day={p_hw:.3f}")

    def per_shot(r): return r["duration_s"] + rep
    def shots_b2(r):
        p = min(max(r["p_predicted"], 0.05), 0.95)
        return max(MIN_SHOTS, int(math.ceil(p * (1 - p) / TARGET_SE ** 2 / 100.0) * 100))
    pol = {}
    sel = {"B0": [(r, FIXED_SHOTS) for r in rows],
           "B1": [(r, FIXED_SHOTS) for r in rows if r["two_qubit_gates"] <= GATE_LIMIT],
           "B2": [(r, shots_b2(r)) for r in rows if r["p_predicted"] >= THRESHOLD + MARGIN]}
    for k, items in sel.items():
        jobs = len(items) if k == "B0" else 1
        time = a.overhead * jobs + sum(s * per_shot(r) for r, s in items)
        useful = sum(1 for r, s in items if r["p_on_the_day"] >= THRESHOLD)
        wasted = sum(s * per_shot(r) for r, s in items if r["p_on_the_day"] < THRESHOLD)
        pol[k] = dict(circuits_submitted=len(items), jobs=jobs, shots=sum(s for _, s in items), qpu_seconds=time,
                      useful_results=useful, useful_per_minute=useful / (time / 60), seconds_on_failed_circuits=wasted,
                      fits_allowance=time <= a.allowance)
        print(k, {kk: (round(v, 2) if isinstance(v, float) else v) for kk, v in pol[k].items()})
    missed = [r["name"] for r in rows if r["p_predicted"] < THRESHOLD + MARGIN and r["p_on_the_day"] >= THRESHOLD]
    false_keep = [r["name"] for r in rows if r["p_predicted"] >= THRESHOLD + MARGIN and r["p_on_the_day"] < THRESHOLD]
    out = dict(settings=dict(threshold=THRESHOLD, margin=MARGIN, target_se=TARGET_SE, min_shots=MIN_SHOTS, fixed_shots=FIXED_SHOTS,
                             gate_limit=GATE_LIMIT, overhead_s=a.overhead, allowance_s=a.allowance,
                             rep_delay_s=rep, time_model=TIME_MODEL, simulated_shots=sim_shots,
                             drift="errors x 1.3 x lognormal(0, 0.3), seed %d" % SEED),
               circuits=rows, policies=pol, b2_dropped_but_useful=missed, b2_kept_but_failed=false_keep)
    fn = "lab3_planner_results_quick.json" if a.quick else "lab3_planner_results.json"
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), fn), "w"), indent=1)

if __name__ == "__main__":
    main()
