import sqlite3
import json
import os
from datetime import datetime, timezone

DB_PATH = os.getenv("DB_PATH", "data/opsgenie.db")


def _conn():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_reports_table():
    with _conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS triage_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            server_id TEXT, metric TEXT, value REAL,
            root_cause TEXT, confidence REAL,
            evidence TEXT, recommended_action TEXT,
            duration_sec REAL, created_at TEXT)""")


def save_report(alert: dict, report: dict, duration_sec: float = 0.0) -> int:
    with _conn() as c:
        cur = c.execute(
            """INSERT INTO triage_reports
               (server_id, metric, value, root_cause, confidence,
                evidence, recommended_action, duration_sec, created_at)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (alert["server_id"], alert["metric"], alert["value"],
             report.get("root_cause"), report.get("confidence"),
             json.dumps(report.get("evidence", [])),
             report.get("recommended_action"),
             duration_sec, datetime.now(timezone.utc).isoformat()))
        return cur.lastrowid


def list_reports(limit: int = 50) -> list[dict]:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM triage_reports ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["evidence"] = json.loads(d["evidence"] or "[]")
        out.append(d)
    return out
