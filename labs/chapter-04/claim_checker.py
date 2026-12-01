"""Lab 4.5: a claim checker that keeps a dated evidence log.

Each announcement is recorded as one entry in a JSON file (claims.json by
default). The entry gives the claim it bears on (A, B or C of Table 1.1), the
date, the answers to the seven checklist items of section 4.6, and any later
published classical method that matched the result. Answers are "yes", "no",
"?" (not settled by the sources the reader has) or "n/a".

The checker applies the four-question test of Fig. 1.6:
  Q1 which claim the announcement bears on;
  Q4 is applied first when the task plainly does not bear on AI (item 7 is
     "no"), because no further information could change that outcome;
  Q2 the classical baseline (item 2, and any published classical match);
  Q3 the full costs (item 3);
  Q4 the scale and relevance of the task (item 7).
It prints a verdict for each entry as of the checking date, lists
the information that is missing, and appends one dated line per entry to
evidence_log.csv. The annual review of Chapter 12 reads that log.

Usage:  python claim_checker.py [claims.json] [--today YYYY-MM-DD] [--no-log]
"""
import argparse, csv, datetime as dt, json, os

ITEMS = {1: "task defined and answer checkable", 2: "best classical baseline", 3: "all costs counted",
         4: "advantage grows with size", 5: "error bars and repetitions", 6: "reproduced independently",
         7: "task limits AI, at useful size"}
HERE = os.path.dirname(os.path.abspath(__file__))


def verdict(e, as_of):
    """Return (outcome, deciding question, missing items) for entry e as of date as_of."""
    claim = e["claim"]
    match = e.get("classical_match")
    matched = bool(match) and match["date"] <= as_of
    it = {int(k): v for k, v in e["items"].items()}
    missing = [ITEMS[k] for k in sorted(it) if it[k] == "?"]
    if it[7] == "no":
        tail = f"; classical match published {match['date'][:4]}" if matched else ""
        return f"Narrow result; does not move Claim {claim}{tail}", "Q4", missing
    if matched or it[2] == "no":
        return f"Counts against Claim {claim} for this task", "Q2", missing
    if it[2] == "?":
        return "Cannot be judged yet: classical baseline missing", "Q2", missing
    if it[3] != "yes":
        return "Cannot be judged yet: cost account missing", "Q3", missing
    if it[7] == "?":
        return "Cannot be judged yet: relevance to AI unclear", "Q4", missing
    robust = all(it[k] == "yes" for k in (4, 5, 6))
    return (f"Evidence for Claim {claim}" + ("" if robust else "; robustness not yet shown")), "all four", missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("records", nargs="?", default=os.path.join(HERE, "claims.json"))
    ap.add_argument("--today", default=dt.date.today().isoformat())
    ap.add_argument("--no-log", action="store_true")
    a = ap.parse_args()
    entries = json.load(open(a.records))
    rows = []
    for e in entries:
        v1, q1, miss = verdict(e, a.today)
        rows.append(dict(id=e["id"], label=e["label"], claim=e["claim"], date=e["date"], items=e["items"],
                         verdict=v1, deciding_question=q1, missing=miss,
                         source=e.get("source", ""), classical_match=e.get("classical_match")))
        print(f"{e['label']}\n  {v1} (decided at {q1})")
        if miss: print("  still to find out: " + "; ".join(miss))
    json.dump(dict(today=a.today, results=rows), open(os.path.join(HERE, "claim_checker_results.json"), "w"), indent=1)
    if not a.no_log:
        path = os.path.join(HERE, "evidence_log.csv"); new = not os.path.exists(path)
        with open(path, "a", newline="") as fh:
            w = csv.writer(fh)
            if new: w.writerow(["checked_on", "id", "claim", "announced", "verdict", "deciding_question"])
            for r in rows: w.writerow([a.today, r["id"], r["claim"], r["date"], r["verdict"], r["deciding_question"]])


if __name__ == "__main__":
    main()
