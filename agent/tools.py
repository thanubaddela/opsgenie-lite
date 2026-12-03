"""Stub tools (task 2.1) + docstrings the LLM reads (task 2.2).

Return formats follow CONTRACT.md. Person 1 replaces the bodies of the first
three with real DB queries (tasks 1.5-1.7) WITHOUT changing the signatures.
Person 3 owns the real send_notification (task 3.3); the stub here only logs.

The docstring is the tool description the model sees, so it says WHAT the tool
returns and WHEN to use it. Keep them short and concrete.
"""
from typing import List
from langchain_core.tools import tool


@tool
def get_server_status(server_id: str) -> dict:
    """Get the current status of a server: temperature (C), CPU %, memory %,
    disk errors, network latency (ms) and overall performance (normal/reduced).
    Use this first to see how a server is doing right now."""
    return {"server_id": server_id, "temp_c": 93.5, "cpu_pct": 86.2, "mem_pct": 41.0,
            "disk_errors": 1, "net_latency_ms": 19.3, "performance": "reduced"}  # STUB: cooling


@tool
def get_recent_alerts(server_id: str, minutes: int = 30) -> List[dict]:
    """Get the alerts raised on a server in the last N minutes. Each alert has a
    timestamp, metric (temp_c, cpu_pct, mem_pct, disk_errors, net_latency_ms),
    value and severity (low/medium/high). Use this to see which signals fired
    together before diagnosing."""
    return [{"timestamp": "2026-12-01T10:00:00", "metric": "temp_c", "value": 93.5, "severity": "high"},
            {"timestamp": "2026-12-01T10:05:00", "metric": "cpu_pct", "value": 86.2, "severity": "medium"}]


@tool
def query_incident_history(symptoms: str, limit: int = 5) -> List[dict]:
    """Find past incidents whose symptoms are similar to the given symptoms text,
    for example 'high temperature, high CPU, reduced performance'. Returns the
    best matches with their root cause and the fix that was applied."""
    return [{"incident_id": "inc-01", "symptoms": "high temperature, high CPU usage, reduced performance",
             "root_cause": "cooling_failure", "fix": "check rack cooling", "match_score": 0.9}]


@tool
def send_notification(severity: str, message: str) -> dict:
    """Send an alert message to the on-call channel (Slack/Discord).
    Use ONLY for severity "high" after you have a diagnosis.
    Args: severity (low|medium|high), message (one or two sentences)."""
    print(f"[STUB notification] {severity}: {message}")
    return {"sent": True}


STUB_TOOLS = [get_server_status, get_recent_alerts, query_incident_history, send_notification]
