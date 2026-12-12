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


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_reports_table():
    with _conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS triage_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            server_id TEXT, metric TEXT, value REAL,
            root_cause TEXT, confidence REAL,
            evidence TEXT, recommended_action TEXT,
            duration_sec REAL, created_at TEXT,
            status TEXT DEFAULT 'done')""")
        # Older databases (created before background processing) have no
        # status column. Add it; existing rows count as finished.
        cols = [r[1] for r in c.execute("PRAGMA table_info(triage_reports)")]
        if "status" not in cols:
            c.execute(
                "ALTER TABLE triage_reports ADD COLUMN status TEXT DEFAULT 'done'")


def create_pending(alert: dict) -> int:
    """Store the incoming alert right away, before the agent has run."""
    with _conn() as c:
        cur = c.execute(
            """INSERT INTO triage_reports
               (server_id, metric, value, status, created_at)
               VALUES (?,?,?,?,?)""",
            (alert["server_id"], alert["metric"], alert["value"],
             "processing", _now()))
        return cur.lastrowid


def complete_report(incident_id: int, report: dict, duration_sec: float = 0.0):
    """Fill in the diagnosis once the agent has finished."""
    with _conn() as c:
        c.execute(
            """UPDATE triage_reports
               SET root_cause=?, confidence=?, evidence=?,
                   recommended_action=?, duration_sec=?, status='done'
               WHERE id=?""",
            (report.get("root_cause"), report.get("confidence"),
             json.dumps(report.get("evidence", [])),
             report.get("recommended_action"), duration_sec, incident_id))


def save_report(alert: dict, report: dict, duration_sec: float = 0.0) -> int:
    """Store alert and finished diagnosis in one step (kept for scripts)."""
    incident_id = create_pending(alert)
    complete_report(incident_id, report, duration_sec)
    return incident_id


def _row_to_dict(row) -> dict:
    d = dict(row)
    d["evidence"] = json.loads(d["evidence"] or "[]")
    return d


def get_report(incident_id: int):
    with _conn() as c:
        row = c.execute(
            "SELECT * FROM triage_reports WHERE id=?", (incident_id,)
        ).fetchone()
    return _row_to_dict(row) if row else None


def list_reports(limit: int = 50) -> list[dict]:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM triage_reports ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [_row_to_dict(r) for r in rows]
