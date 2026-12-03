"""Runs the agent on real alerts from Person 1's database and prints expected vs actual.
   python run_scenarios.py           -> run the agent (needs LLM key)
   python run_scenarios.py --dry     -> only list the alerts it would test
Ground truth (true_cause) is read straight from the DB, never shown to the agent."""
import csv, sqlite3, sys
from tools import DB_PATH


def build_cases():
    con = sqlite3.connect(DB_PATH); con.row_factory = sqlite3.Row
    cases = []
    for (sid,) in con.execute("SELECT server_id FROM server_status ORDER BY server_id").fetchall():
        a = con.execute("SELECT * FROM alerts WHERE server_id=? ORDER BY timestamp DESC, id DESC LIMIT 1", (sid,)).fetchone()
        if not a or a["true_cause"] == "normal":
            continue
        cases.append({"alert": {"alert_id": f"S-{sid}", "server_id": sid, "metric": a["metric"],
                                "value": a["value"], "severity": a["severity"], "timestamp": a["timestamp"]},
                      "expected": a["true_cause"]})
    return cases


if __name__ == "__main__":
    cases = build_cases()
    if "--dry" in sys.argv:
        for c in cases: print(c["expected"].ljust(20), c["alert"])
        sys.exit()
    from agent import run_triage
    rows, ok = [], 0
    for c in cases:
        r = run_triage(c["alert"])
        hit = r["root_cause"] == c["expected"]; ok += hit
        rows.append([c["alert"]["server_id"], c["expected"], r["root_cause"], r["confidence"], "PASS" if hit else "FAIL", r["seconds"]])
        print(rows[-1])
    print(f"\nAccuracy: {ok}/{len(cases)}")
    with open("scenario_results.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["server", "expected", "actual", "confidence", "result", "seconds"]); w.writerows(rows)
