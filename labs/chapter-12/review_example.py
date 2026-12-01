"""Illustration for Fig. 12.3: what an annual review shows when the evidence moves.

Runs the models of annual_review.py three times: with the 2026 defaults, and with
two hypothetical sets of 2027 inputs built from the ends of the ranges the labs
already use. The hypothetical inputs are not forecasts; they show how far each
dated estimate moves when one or two inputs change.
  faster: task-horizon doubling 4 to 6 months; useful error-corrected computer
          2030 to 2036; connectome tenfold every 3 to 5 years
  slower: task-horizon doubling 8 to 12 months; useful error-corrected computer
          2038 to 2048; connectome tenfold every 6 to 8 years
Writes review_example_results.json.
"""
import copy, json, os
import annual_review as A

HERE = os.path.dirname(os.path.abspath(__file__))
base = json.load(open(os.path.join(HERE, "review_inputs.json")))
CHANGES = {"faster": {"agi_lab_2_1": {"DOUBLING_MONTHS": [4.0, 6.0]}, "singularity_lab_9_1": {"FTQC_YEAR": [2030.0, 2036.0]},
                      "brain_lab_10_3": {"years_per_tenfold": [3.0, 5.0]}},
           "slower": {"agi_lab_2_1": {"DOUBLING_MONTHS": [8.0, 12.0]}, "singularity_lab_9_1": {"FTQC_YEAR": [2038.0, 2048.0]},
                      "brain_lab_10_3": {"years_per_tenfold": [6.0, 8.0]}}}
out = {"changes": CHANGES, "runs": {}}
for name in ("2026 defaults", "faster", "slower"):
    I = copy.deepcopy(base)
    for sec, kv in CHANGES.get(name, {}).items():
        I[sec].update(kv)
    _, agi = A.agi_forecast(I["agi_lab_2_1"], 200_000)
    s = A.singularity(I["singularity_lab_9_1"], I["agi_lab_2_1"], 100_000)
    out["runs"][name] = {"AGI": A.q3(agi), "Transition, no quantum": A.q3(s["no quantum"]),
                         "Transition, quantum hypothesis": A.q3(s["quantum hypothesis"]),
                         "Human brain emulation": A.q3(A.brain(I["brain_lab_10_3"]))}
    print(name, out["runs"][name])
json.dump(out, open(os.path.join(HERE, "review_example_results.json"), "w"), indent=1)
