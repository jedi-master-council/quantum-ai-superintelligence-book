"""Chapter 7, Lab 7.5: the surface code below and above its threshold.

Stim builds a memory experiment for the rotated surface code: one logical qubit is prepared,
held for 3d rounds of error correction and measured. Every operation fails with probability p
(two-qubit gates, idling data qubits, resets and measurements). PyMatching decodes each shot
with minimum-weight perfect matching. The lab sweeps the code distance d and the physical error
rate p and reports the logical error rate per round.

Requires:  pip install stim pymatching
Usage:     python lab7_surface_code.py [results.json] [--quick]
"""
import json, sys, time
import numpy as np
import stim, pymatching

args = [a for a in sys.argv[1:] if not a.startswith("--")]
OUT = args[0] if args else "lab7_surface_code_results.json"
QUICK = "--quick" in sys.argv
SHOTS = 20_000 if QUICK else 400_000
DISTANCES = (3, 5, 7)
RATES = (0.001, 0.002, 0.003, 0.005, 0.007, 0.010)
rng_seed = 20261202

def circuit(d, p):
    return stim.Circuit.generated(
        "surface_code:rotated_memory_z", distance=d, rounds=3 * d,
        after_clifford_depolarization=p, before_round_data_depolarization=p,
        before_measure_flip_probability=p, after_reset_flip_probability=p)

def run(d, p, shots):
    c = circuit(d, p)
    dem = c.detector_error_model(decompose_errors=True)
    matcher = pymatching.Matching.from_detector_error_model(dem)
    det, obs = c.compile_detector_sampler(seed=rng_seed + 1000 * d + int(p * 1e4)).sample(shots, separate_observables=True)
    pred = matcher.decode_batch(det)
    errors = int(np.sum(np.any(pred != obs, axis=1)))
    rounds = 3 * d
    p_shot = errors / shots
    # logical error per round, from the error per shot over `rounds` rounds
    per_round = 0.5 * (1 - (1 - 2 * p_shot) ** (1 / rounds)) if p_shot < 0.5 else 0.5
    return {"distance": d, "physical_error": p, "rounds": rounds, "shots": shots, "logical_errors": errors,
            "logical_error_per_shot": p_shot, "logical_error_per_round": per_round,
            "data_qubits": d * d, "physical_qubits": 2 * d * d - 1, "detectors": c.num_detectors}

t0 = time.time()
rows = []
for d in DISTANCES:
    for p in RATES:
        r = run(d, p, SHOTS); rows.append(r)
        print(f"d={d} p={p:.3f}  qubits={r['physical_qubits']:3d}  errors={r['logical_errors']:6d}/{SHOTS}  per round={r['logical_error_per_round']:.3e}")

def per_round(d, p):
    return next(r["logical_error_per_round"] for r in rows if r["distance"] == d and r["physical_error"] == p)

suppression = []
for p in RATES:
    e3, e5, e7 = (per_round(d, p) for d in DISTANCES)
    suppression.append({"physical_error": p,
                        "lambda_3_to_5": e3 / e5 if e5 > 0 else None,
                        "lambda_5_to_7": e5 / e7 if e7 > 0 else None})
    s = suppression[-1]
    print(f"p={p:.3f}  suppression 3->5: {s['lambda_3_to_5'] and round(s['lambda_3_to_5'], 2)}   5->7: {s['lambda_5_to_7'] and round(s['lambda_5_to_7'], 2)}")

res = {"shots_per_point": SHOTS, "noise": "uniform circuit-level depolarising noise, probability p for every operation",
       "decoder": "minimum-weight perfect matching (PyMatching)", "rounds": "3 x distance",
       "versions": {"stim": stim.__version__, "pymatching": pymatching.__version__},
       "points": rows, "suppression": suppression, "seconds": round(time.time() - t0, 1)}
json.dump(res, open(OUT, "w"), indent=1)
print("written", OUT, f"({res['seconds']} s)")
