"""Chapter 3, Labs 3.3 and 3.4: testing entanglement with Bell's inequality, and reading a processor's
calibration data.

Lab 3.3  CHSH test. A Bell pair is measured with Alice's setting at angle 0 or pi/2 and Bob's at pi/4 or 3pi/4
         (rotations RY(-angle) before measuring in the Z basis). The correlation E for each pair of settings is
         P(same) - P(different), and S = E(a,b) - E(a,b') + E(a',b) + E(a',b'). Any model with predetermined
         local values gives |S| <= 2; quantum mechanics allows up to 2*sqrt(2), about 2.83.
Lab 3.4  Calibration data of IBM Fez (the FakeFez snapshot): distributions of two-qubit (CZ) gate errors,
         readout errors and relaxation times T1. Then every chain of six connected qubits is scored by
         the product of (1 - error) over their five CZ gates and six readouts, and a six-qubit GHZ state is run on
         the best and the worst chain under the Fez noise model.
"""
import json, sys
import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime.fake_provider import FakeFez

OUT = sys.argv[1] if len(sys.argv) > 1 else "lab3_extensions_results.json"
be = FakeFez(); sim = AerSimulator.from_backend(be, seed_simulator=31); ideal = AerSimulator(seed_simulator=31)
res = {}

# ---------------------------------------------------------------- Lab 3.3
A = {"a": 0.0, "a'": np.pi / 2}; B = {"b": np.pi / 4, "b'": 3 * np.pi / 4}
def chsh(simulator, transpile_to):
    E = {}
    for an, a in A.items():
        for bn, b in B.items():
            qc = QuantumCircuit(2, 2); qc.h(0); qc.cx(0, 1)
            qc.ry(-a, 0); qc.ry(-b, 1); qc.measure([0, 1], [0, 1])
            t = transpile(qc, transpile_to, optimization_level=1, seed_transpiler=3)
            c = simulator.run(t, shots=8000).result().get_counts()
            same = c.get("00", 0) + c.get("11", 0); E[an + bn] = (2 * same - 8000) / 8000
    S = E["ab"] - E["ab'"] + E["a'b"] + E["a'b'"]
    return E, S
Ei, Si = chsh(ideal, ideal); En, Sn = chsh(sim, be)
res["chsh"] = dict(ideal=dict(E=Ei, S=Si), fez=dict(E=En, S=Sn), classical_bound=2.0, quantum_bound=float(2 * np.sqrt(2)))
print("CHSH", Si, Sn)

# ---------------------------------------------------------------- Lab 3.4
tg = be.target
cz = {k: v.error for k, v in tg["cz"].items() if v is not None and v.error is not None}
ro = {k[0]: v.error for k, v in tg["measure"].items() if v is not None and v.error is not None}
t1 = [p.t1 * 1e6 for p in (be.qubit_properties(i) for i in range(be.num_qubits)) if p is not None and p.t1 is not None]
uniq = {}
for (a, b), e in cz.items(): uniq[tuple(sorted((a, b)))] = e          # each coupler is listed in both directions
cz_err = np.array(list(uniq.values())); ro_err = np.array(list(ro.values()))
res["calibration"] = dict(qubits=be.num_qubits, cz_pairs=len(uniq), cz_broken=int(np.sum(cz_err >= 0.5)),
                          cz_error_quantiles=[float(np.percentile(cz_err, p)) for p in (10, 50, 90)], cz_error_max=float(cz_err.max()),
                          readout_error_quantiles=[float(np.percentile(ro_err, p)) for p in (10, 50, 90)],
                          t1_us_quantiles=[float(np.percentile(t1, p)) for p in (10, 50, 90)],
                          cz_errors=cz_err.tolist(), readout_errors=ro_err.tolist(), t1_us=t1)
adj = {}
for (a, b) in cz: adj.setdefault(a, set()).add(b); adj.setdefault(b, set()).add(a)
chains = set()
def extend(path):
    if len(path) == 6:
        if path[0] < path[-1]: chains.add(tuple(path))      # count each chain once, not in both directions
        return
    for q in adj[path[-1]]:
        if q not in path: extend(path + [q])
for q in adj: extend([q])
def score(p):
    s = 1.0
    for a, b in zip(p, p[1:]): s *= 1 - cz.get((a, b), cz.get((b, a), 0.5))
    for q in p: s *= 1 - ro.get(q, 0.5)
    return s
ranked = sorted(chains, key=score)
worst, best = ranked[0], ranked[-1]
def ghz6(layout):
    qc = QuantumCircuit(6, 6); qc.h(0)
    for i in range(5): qc.cx(i, i + 1)
    qc.measure(range(6), range(6))
    t = transpile(qc, be, initial_layout=list(layout), optimization_level=1, seed_transpiler=3)
    c = sim.run(t, shots=8000).result().get_counts()
    return (c.get("000000", 0) + c.get("111111", 0)) / 8000, int(t.count_ops().get("cz", 0))
gb, nb = ghz6(best); gw, nw = ghz6(worst)
gd = None
qc = QuantumCircuit(6, 6); qc.h(0)
for i in range(5): qc.cx(i, i + 1)
qc.measure(range(6), range(6))
td = transpile(qc, be, optimization_level=3, seed_transpiler=3)
gd = sim.run(td, shots=8000).result().get_counts(); gd = (gd.get("000000", 0) + gd.get("111111", 0)) / 8000
res["layout"] = dict(chains_scored=len(chains), best_chain=list(best), worst_chain=list(worst),
                     best_score=score(best), worst_score=score(worst), ghz_best=gb, ghz_worst=gw, ghz_transpiler_choice=gd,
                     cz_best=nb, cz_worst=nw)
print(res["layout"]); print({k: v for k, v in res["calibration"].items() if not isinstance(v, list) or len(v) < 5})
json.dump(res, open(OUT, "w"), indent=1)
