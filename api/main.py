import time
from fastapi import FastAPI
from api.models import Alert
from api.notifier import send_notification
from api.reports_db import init_reports_table, save_report, list_reports

# --- agent hookup: replace this block once we know the real function ---
try:
    from agent import run_triage          # TODO: adjust name/path from run_demo.py
    AGENT_AVAILABLE = True
except Exception as e:                    # e.g. blocked DLL on this laptop
    print("Agent not available, using dummy:", e)
    AGENT_AVAILABLE = False

    def run_triage(alert: dict) -> dict:
        return {"root_cause": "dummy", "confidence": 0.0,
                "evidence": ["dummy response (agent not loaded)"],
                "recommended_action": "none"}
# ----------------------------------------------------------------------

app = FastAPI(title="OpsGenie-Lite")
init_reports_table()


@app.get("/health")
def health():
    return {"status": "ok", "agent_loaded": AGENT_AVAILABLE}


@app.post("/alerts")
def ingest(alert: Alert):
    start = time.time()
    try:
        report = run_triage(alert.model_dump())
    except Exception as e:
        report = {"root_cause": "unknown", "confidence": 0.0,
                  "evidence": [f"agent error: {e}"],
                  "recommended_action": "manual investigation"}
    duration = time.time() - start
    save_report(alert.model_dump(), report, duration)
    send_notification(
        "ops-oncall",
        f"{alert.server_id}: {report.get('root_cause')} "
        f"(conf {report.get('confidence')}). Action: {report.get('recommended_action')}")
    return {**report, "duration_sec": round(duration, 2)}


@app.get("/incidents")
def incidents(limit: int = 50):
    return list_reports(limit)
