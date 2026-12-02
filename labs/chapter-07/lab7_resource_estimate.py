"""Chapter 7, Lab 7.6: what an error-corrected quantum simulation would cost.

The four-spin magnet of Lab 4.4 is scaled up to square lattices of up to 20 x 20 spins, sizes that
exact classical simulation cannot follow, and the Microsoft Quantum resource estimator computes
the physical qubits and the running time that the same Trotter circuit would need on a
fault-tolerant machine using the surface code. Two hardware assumptions are compared: every
physical operation failing once in 1,000 and once in 10,000.

Requires:  pip install "qdk[qre]" cirq-core      (no cloud account is needed)
Usage:     python lab7_resource_estimate.py [results.json]
"""
import json, sys, time, importlib.metadata as md
import numpy as np
import cirq
from qdk.qre import estimate
from qdk.qre.application import CirqApplication
from qdk.qre.models import GateBased, SurfaceCode, RoundBasedFactory

OUT = sys.argv[1] if len(sys.argv) > 1 else "lab7_resource_estimate_results.json"
J = H = 1.0
DT, STEPS = 0.25, 10             # the step and the number of steps of Lab 4.4 (evolution to time 2.5)
GATE_NS, MEAS_NS = 100, 500      # gate and measurement times of the estimator's documented example
MAX_ERROR = 0.01                 # the whole computation may fail once in 100 runs

def ising_lattice(L):
    """First-order Trotter circuit for the transverse-field Ising model on an L x L square lattice."""
    qubits = cirq.GridQubit.rect(L, L); inside = set(qubits); c = cirq.Circuit(); bonds = 0
    for step in range(STEPS):
        for q in qubits:
            for nb in (cirq.GridQubit(q.row, q.col + 1), cirq.GridQubit(q.row + 1, q.col)):
                if nb in inside:
                    c.append(cirq.ZZPowGate(exponent=2 * J * DT / np.pi)(q, nb)); bonds += step == 0
        c.append(cirq.rx(2 * H * DT).on_each(qubits))
    return c, bonds

t0 = time.time()
rows = []
for L in (4, 6, 10, 14, 20):
    circ, bonds = ising_lattice(L)
    app = CirqApplication(circ)
    for err in (1e-3, 1e-4):
        arch = GateBased(error_rate=err, gate_time=GATE_NS, measurement_time=MEAS_NS)
        table = estimate(app, arch, isa_query=SurfaceCode.q() * RoundBasedFactory.q(), max_error=MAX_ERROR)
        df = table.as_frame().sort_values("qubits").reset_index(drop=True)
        fewest, fastest = df.iloc[0], df.iloc[-1]
        row = {"lattice": L, "spins": L * L, "bonds": bonds, "rotations": STEPS * (bonds + L * L),
               "physical_error": err, "solutions": int(len(df)),
               "fewest_qubits": {"physical_qubits": int(fewest["qubits"]), "runtime_s": fewest["runtime"].total_seconds(), "error": float(fewest["error"])},
               "fastest": {"physical_qubits": int(fastest["qubits"]), "runtime_s": fastest["runtime"].total_seconds(), "error": float(fastest["error"])}}
        row["physical_per_spin"] = row["fewest_qubits"]["physical_qubits"] / (L * L)
        rows.append(row)
        print(f"{L:2d} x {L:<2d} p={err:.0e}  fewest qubits: {row['fewest_qubits']['physical_qubits']:>10,d} in {row['fewest_qubits']['runtime_s']:.3f} s"
              f"   fastest: {row['fastest']['physical_qubits']:>10,d} in {row['fastest']['runtime_s']:.3f} s   ({len(df)} trade-offs)")

res = {"model": "transverse-field Ising model on a square lattice, J = h = 1, first-order Trotter, step 0.25, 10 steps",
       "architecture": {"gate_time_ns": GATE_NS, "measurement_time_ns": MEAS_NS}, "max_error": MAX_ERROR,
       "error_correction": "surface code with round-based magic-state factories (estimator defaults)",
       "versions": {"qdk": md.version("qdk"), "cirq": cirq.__version__}, "rows": rows, "seconds": round(time.time() - t0, 1)}
json.dump(res, open(OUT, "w"), indent=1)
print("written", OUT)
