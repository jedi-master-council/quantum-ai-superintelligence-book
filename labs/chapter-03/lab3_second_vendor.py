"""Chapter 3, Lab 3.6: the circuits of Lab 3.1 under a second vendor's noise.

Google publishes median calibration data for its Willow processor inside the open-source Cirq
library. The Quantum Virtual Machine turns that data into a noise model, so the Bell pair and the
GHZ chains of Lab 3.1 can be repeated without an account and compared with the IBM Fez noise model
used in the rest of the book. Nothing here touches Google hardware: it is a simulation with
published noise data, exactly as Lab 3.1 is for IBM.

Requires:  pip install cirq-core cirq-google qsimcirq
Usage:     python lab3_second_vendor.py [results.json]      (reads lab3_results.json for the IBM numbers)
"""
import json, os, sys
import numpy as np
import cirq, cirq_google, qsimcirq

OUT = sys.argv[1] if len(sys.argv) > 1 else "lab3_second_vendor_results.json"
PROCESSOR = "willow_pink"
SHOTS = 4000                      # as in Lab 3.1
SEED = 20261202

cal = cirq_google.engine.load_median_device_calibration(PROCESSOR)
props = cirq_google.engine.load_device_noise_properties(PROCESSOR)
noise = cirq_google.NoiseModelFromGoogleNoiseProperties(props)
device = cirq_google.engine.create_device_from_processor_id(PROCESSOR)
graph = device.metadata.nx_graph
qubits = sorted(graph.nodes)

def find_line(n):
    """A path of n connected qubits, found by depth-first search from each qubit in turn."""
    def extend(path):
        if len(path) == n:
            return path
        for nb in sorted(graph.neighbors(path[-1])):
            if nb not in path:
                found = extend(path + [nb])
                if found:
                    return found
        return None
    for start in qubits:
        p = extend([start])
        if p:
            return p
    raise RuntimeError("no line found")

LINE = find_line(12)

def ghz(n):
    q = LINE[:n]
    c = cirq.Circuit(cirq.H(q[0]), [cirq.CNOT(q[i], q[i + 1]) for i in range(n - 1)], cirq.measure(*q, key="m"))
    return cirq.optimize_for_target_gateset(c, gateset=cirq.CZTargetGateset())

def counts(circuit, sim, n):
    r = sim.run(circuit, repetitions=SHOTS)
    bits = r.measurements["m"]
    keys, cnt = np.unique(["".join(map(str, row)) for row in bits], return_counts=True)
    return dict(zip(map(str, keys), map(int, cnt)))

ideal = qsimcirq.QSimSimulator(seed=SEED)
noisy = qsimcirq.QSimSimulator(noise=noise, seed=SEED)

def median(metric):
    vals = [v[0] for v in cal[metric].values()]
    return float(np.median(vals))

res = {"processor": PROCESSOR, "qubits_on_device": len(qubits), "couplers": graph.number_of_edges(),
       "shots": SHOTS, "line": [str(q) for q in LINE],
       "calibration_medians": {k: median(k) for k in sorted(cal.keys()) if all(len(v) == 1 for v in cal[k].values())},
       "versions": {"cirq": cirq.__version__, "qsimcirq": qsimcirq.__version__}}

bell = ghz(2)
res["bell_ideal"] = counts(bell, ideal, 2)
res["bell_noisy"] = counts(bell, noisy, 2)
res["bell_ops"] = {str(k): int(v) for k, v in zip(*np.unique([type(op.gate).__name__ for op in bell.all_operations()], return_counts=True))}
print("Bell ideal", res["bell_ideal"]); print("Bell noisy", res["bell_noisy"])

ibm = {}
src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lab3_results.json")
if os.path.exists(src):
    ibm = {g["n"]: g["p_correct"] for g in json.load(open(src))["ghz"]}

res["ghz"] = []
for n in range(2, 13):
    c = ghz(n)
    cn = counts(c, noisy, n)
    p = (cn.get("0" * n, 0) + cn.get("1" * n, 0)) / SHOTS
    two = sum(1 for op in c.all_operations() if len(op.qubits) == 2)
    res["ghz"].append({"n": n, "p_correct": p, "two_qubit_gates": two, "ibm_fez_p_correct": ibm.get(n)})
    print(f"GHZ {n:2d}  Willow model {p:.3f}   IBM Fez model {ibm.get(n)}")

json.dump(res, open(OUT, "w"), indent=1)
print("written", OUT)
