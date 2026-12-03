"""Runs the agent on real alerts from Person 1's database and prints expected vs actual.
   python run_scenarios.py           -> run the agent (needs LLM key)
   python run_scenarios.py --dry     -> only list the alerts it would test
Ground truth (true_cause) is read straight from the DB, never shown to the agent."""
import csv, sqlite3, sys
from tools import DB_PATH


HARD_SERVERS = {"srv-07", "srv-08", "srv-09"}   # overlapping-signal cases (see generate_data.py)
SEV = {"high": 3, "medium": 2, "low": 1}


def build_cases():
    """One alert per server: the most severe alert of that server's latest sample."""
    con = sqlite3.connect(DB_PATH); con.row_factory = sqlite3.Row
    cases = []
    for (sid,) in con.execute("SELECT server_id FROM server_status ORDER BY server_id").fetchall():
        t = con.execute("SELECT MAX(timestamp) FROM alerts WHERE server_id=?", (sid,)).fetchone()[0]
        rows = con.execute("SELECT * FROM alerts WHERE server_id=? AND timestamp=?", (sid, t)).fetchall()
        upd = con.execute("SELECT updated_at FROM server_status WHERE server_id=?", (sid,)).fetchone()[0]
        if not rows or t != upd or rows[0]["true_cause"] == "normal":
            continue        # healthy server: its latest sample raised no alert
        a = max(rows, key=lambda r: (SEV[r["severity"]], -r["id"]))
        cases.append({"level": "hard" if sid in HARD_SERVERS else "clear", "expected": a["true_cause"],
                      "alert": {"alert_id": f"S-{sid}", "server_id": sid, "metric": a["metric"],
                                "value": a["value"], "severity": a["severity"], "timestamp": a["timestamp"]}})
    return cases


if __name__ == "__main__":
    cases = build_cases()
    if "--dry" in sys.argv:
        for c in cases: print(c["level"].ljust(6), c["expected"].ljust(20), c["alert"])
        sys.exit()
    from agent import run_triage
    rows, ok = [], 0
    for c in cases:
        r = run_triage(c["alert"])
        hit = r["root_cause"] == c["expected"]; ok += hit
        rows.append([c["alert"]["server_id"], c["level"], c["expected"], r["root_cause"], r["confidence"], "PASS" if hit else "FAIL", r["seconds"]])
        print(rows[-1])
    print(f"\nAccuracy: {ok}/{len(cases)}")
    for lv in ("clear", "hard"):
        sub = [r for r in rows if r[1] == lv]
        print(f"  {lv}: {sum(r[5] == 'PASS' for r in sub)}/{len(sub)}")
    with open("scenario_results.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["server", "level", "expected", "actual", "confidence", "result", "seconds"]); w.writerows(rows)
