"""Chapter 8, Lab 8.4: checking the energy arithmetic against the data centres that exist.

Epoch AI publishes an open table of large AI data centres with its own estimates of each site's
computing power (in NVIDIA H100 equivalents), electrical power and capital cost, built from
satellite images, permits and public documents. The lab reads a dated copy of that table and
asks three questions of it, using the constants of Lab 8.3:
  1. How much power does a site draw for each H100 equivalent it holds?
  2. How large a training run could the largest site, and all listed sites together, complete in 120 days?
  3. How far is that from the run of 2e29 operations that Lab 8.3 priced at about 41 GW?

Data: Epoch AI, 'AI data centers', https://epoch.ai/data/ai-data-centers, Creative Commons Attribution.
The copy in data/ was downloaded on 2 December 2026; --update fetches the current table instead.

Requires:  pip install pandas
Usage:     python lab8_data_centres.py [results.json] [--update]
"""
import io, json, os, sys, urllib.request
import pandas as pd

args = [a for a in sys.argv[1:] if not a.startswith("--")]
OUT = args[0] if args else "lab8_data_centres_results.json"
HERE = os.path.dirname(os.path.abspath(__file__))
SNAPSHOT = os.path.join(HERE, "data", "epoch_ai_data_centers_2026-12-02.csv")
URL = "https://epoch.ai/data/data_centers/data_centers.csv"

if "--update" in sys.argv:
    raw = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "book-lab"}), timeout=60).read()
    df = pd.read_csv(io.BytesIO(raw)); source = URL + " (downloaded now)"
else:
    df = pd.read_csv(SNAPSHOT); source = os.path.basename(SNAPSHOT)

H, P, C = "Current H100 equivalents", "Current power (MW)", "Current total capital cost (2025 USD billions)"
live = df[(df[H] > 0) & (df[P] > 0)].copy().sort_values(H, ascending=False).reset_index(drop=True)
live["watts_per_h100e"] = live[P] * 1e6 / live[H]

# constants of Lab 8.3
H100_OPS = 9.89e14            # dense BF16 operations per second for one H100
UTIL, DAYS, PUE, BOARD_W = 0.4, 120, 1.2, 700.0
SECONDS = DAYS * 86400
def run_size(h100e):          # operations completed in 120 days at 40% utilisation
    return h100e * H100_OPS * UTIL * SECONDS
TARGET = 2e29
h100_needed = TARGET / (H100_OPS * UTIL * SECONDS)

top = live.iloc[0]
total_h, total_p = float(live[H].sum()), float(live[P].sum())
res = {"source": source, "rows_in_table": int(len(df)), "sites_with_current_compute": int(len(live)),
       "countries": df["Country"].value_counts().to_dict(),
       "largest": {"name": top["Name"], "h100e": float(top[H]), "power_mw": float(top[P]), "capital_cost_busd": float(top[C]),
                   "run_120_days_ops": run_size(float(top[H])), "share_of_target": run_size(float(top[H])) / TARGET},
       "all_sites": {"h100e": total_h, "power_mw": total_p, "capital_cost_busd": float(live[C].sum()),
                     "run_120_days_ops": run_size(total_h), "share_of_target": run_size(total_h) / TARGET},
       "target_run_ops": TARGET, "h100_needed_for_target": h100_needed,
       "watts_per_h100e": {"median": float(live["watts_per_h100e"].median()), "lower_quartile": float(live["watts_per_h100e"].quantile(0.25)),
                           "upper_quartile": float(live["watts_per_h100e"].quantile(0.75)), "largest_site": float(top["watts_per_h100e"]),
                           "lab_8_3_assumption": BOARD_W * PUE},
       "sites_at_or_above_1_gw": int((live[P] >= 1000).sum()),
       "top10": [{"name": r["Name"], "country": r["Country"], "h100e": float(r[H]), "power_mw": float(r[P]),
                  "watts_per_h100e": float(r["watts_per_h100e"])} for _, r in live.head(10).iterrows()]}

print(f"{res['rows_in_table']} rows, {res['sites_with_current_compute']} sites with compute installed")
for r in res["top10"]:
    print(f"  {r['name']:<34s} {r['h100e']:>11,.0f} H100e  {r['power_mw']:>6,.0f} MW  {r['watts_per_h100e']:>5,.0f} W per H100e")
print(f"all sites: {total_h:,.0f} H100e, {total_p:,.0f} MW")
print(f"watts per H100e: median {res['watts_per_h100e']['median']:.0f}, quartiles {res['watts_per_h100e']['lower_quartile']:.0f} to {res['watts_per_h100e']['upper_quartile']:.0f}; Lab 8.3 assumed {BOARD_W * PUE:.0f}")
print(f"largest site in 120 days: {res['largest']['run_120_days_ops']:.2e} operations = {100 * res['largest']['share_of_target']:.1f}% of 2e29")
print(f"all sites in 120 days:    {res['all_sites']['run_120_days_ops']:.2e} operations = {100 * res['all_sites']['share_of_target']:.1f}% of 2e29")
print(f"H100 equivalents needed for 2e29 operations: {h100_needed:,.0f}")
json.dump(res, open(OUT, "w"), indent=1)
print("written", OUT)
