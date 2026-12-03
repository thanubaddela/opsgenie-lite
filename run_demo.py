"""Quick manual run:  python run_demo.py"""
import json
from agent import run_triage

alert = {"alert_id": "A-001", "server_id": "srv-02", "metric": "temp_c",
         "value": 93.5, "severity": "high", "timestamp": "2026-12-01T10:05:00"}
print(json.dumps(run_triage(alert), indent=2))
