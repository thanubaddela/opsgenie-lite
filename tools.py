import os
import re
import sqlite3
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "opsgenie.db")


def _query(sql, params=()):
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in con.execute(sql, params).fetchall()]
    finally:
        con.close()


def get_server_status(server_id: str) -> dict:
    """Get the current status of a server: temperature (C), CPU %, memory %,
    disk errors, network latency (ms) and overall performance (normal/reduced).
    Use this first to see how a server is doing right now."""
    rows = _query(
        "SELECT server_id, temp_c, cpu_pct, mem_pct, disk_errors, net_latency_ms, performance "
        "FROM server_status WHERE server_id = ?", (server_id,))
    if not rows:
        return {"error": f"unknown server '{server_id}'"}
    return rows[0]


def get_recent_alerts(server_id: str, minutes: int = 30) -> list:
    """Get the alerts raised on a server in the last N minutes. Each alert has a
    timestamp, metric (temp_c, cpu_pct, mem_pct, disk_errors, net_latency_ms),
    value and severity (low/medium/high). Use this to see which signals fired
    together before diagnosing."""
    latest = _query("SELECT MAX(timestamp) AS t FROM alerts WHERE server_id = ?", (server_id,))
    if not latest or latest[0]["t"] is None:
        return []
    # the data is simulated, so the window is counted back from the server's latest alert
    end = datetime.fromisoformat(latest[0]["t"])
    start = (end - timedelta(minutes=minutes)).isoformat(timespec="seconds")
    return _query(
        "SELECT timestamp, metric, value, severity FROM alerts "
        "WHERE server_id = ? AND timestamp >= ? ORDER BY timestamp", (server_id, start))


_STOP = {"a", "an", "and", "the", "of", "is", "are", "with", "very", "to", "on", "in", "high_"}


def _tokens(text: str) -> set:
    return {w for w in re.findall(r"[a-z]+", text.lower()) if w not in _STOP}


def query_incident_history(symptoms: str, limit: int = 5) -> list:
    """Find past incidents whose symptoms are similar to the given symptoms text,
    for example 'high temperature, high CPU, reduced performance'. Returns the
    best matches with their root cause and the fix that was applied."""
    want = _tokens(symptoms)
    scored = []
    for inc in _query("SELECT incident_id, symptoms, root_cause, fix FROM incidents"):
        have = _tokens(inc["symptoms"])
        overlap = len(want & have)
        if overlap:
            inc["match_score"] = round(overlap / len(want | have), 2)   # Jaccard similarity
            scored.append(inc)
    scored.sort(key=lambda i: i["match_score"], reverse=True)
    return scored[:limit]