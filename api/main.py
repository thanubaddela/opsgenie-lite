import time
from pathlib import Path
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi import BackgroundTasks, FastAPI, HTTPException
from api.models import Alert
from api.notifier import send_notification
from api.reports_db import (
    init_reports_table, create_pending, complete_report,
    get_report, list_reports,
)

# --- agent hookup ------------------------------------------------------
try:
    from agent import run_triage
    AGENT_AVAILABLE = True
except Exception as e:                    # e.g. blocked DLL on a laptop
    print("Agent not available, using dummy:", e)
    AGENT_AVAILABLE = False

    def run_triage(alert: dict) -> dict:
        return {"root_cause": "dummy", "confidence": 0.0,
                "evidence": ["dummy response (agent not loaded)"],
                "recommended_action": "none"}
# -----------------------------------------------------------------------

app = FastAPI(title="OpsGenie-Lite")
init_reports_table()


def process_incident(incident_id: int, alert: dict) -> None:
    """Runs after the HTTP response has been sent: agent, save, notify."""
    start = time.time()
    try:
        report = run_triage(alert)
    except Exception as e:
        report = {"root_cause": "unknown", "confidence": 0.0,
                  "evidence": [f"agent error: {e}"],
                  "recommended_action": "manual investigation"}
    duration = time.time() - start
    complete_report(incident_id, report, duration)
    try:
        send_notification(
            "ops-oncall",
            f"Incident #{incident_id} {alert['server_id']}: "
            f"{report.get('root_cause')} (conf {report.get('confidence')}). "
            f"Action: {report.get('recommended_action')}")
    except Exception as e:                # a chat outage must not lose the report
        print("Notification failed:", e)


@app.get("/health")
def health():
    return {"status": "ok", "agent_loaded": AGENT_AVAILABLE}


@app.post("/alerts", status_code=202)
def ingest(alert: Alert, background_tasks: BackgroundTasks):
    """Accept the alert, reply at once with an incident id, triage in background."""
    data = alert.model_dump()
    incident_id = create_pending(data)
    background_tasks.add_task(process_incident, incident_id, data)
    return {"incident_id": incident_id, "status": "processing"}


@app.get("/incidents")
def incidents(limit: int = 50):
    return list_reports(limit)


@app.get("/incidents/{incident_id}")
def incident(incident_id: int):
    """Poll this to see whether the diagnosis is ready (status: done)."""
    report = get_report(incident_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return report

@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/dashboard")


@app.get("/dashboard", response_class=HTMLResponse, include_in_schema=False)
def dashboard():
    return (Path(__file__).parent / "dashboard.html").read_text(encoding="utf-8")
