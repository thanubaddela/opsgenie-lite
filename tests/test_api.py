"""API tests. The agent and the Discord webhook are mocked,
so these tests need no LLM key and send no real messages.

POST /alerts answers at once with an incident id and runs the agent in a
background task. FastAPI's TestClient finishes background tasks before
client.post() returns, so after a POST the finished report can be read
with GET /incidents/{id}."""
import pytest
from fastapi.testclient import TestClient

import api.main as main
import api.reports_db as reports_db

FAKE_REPORT = {
    "root_cause": "cooling_failure",
    "confidence": 0.9,
    "evidence": ["temp high", "similar past incident"],
    "recommended_action": "move workload",
}
ALERT = {"server_id": "srv-14", "metric": "temp", "value": 92}


@pytest.fixture
def client(tmp_path, monkeypatch):
    # use a throwaway database, never the real one
    monkeypatch.setattr(reports_db, "DB_PATH", str(tmp_path / "test.db"))
    reports_db.init_reports_table()
    monkeypatch.setattr(main, "run_triage", lambda alert: dict(FAKE_REPORT))
    monkeypatch.setattr(main, "send_notification",
                        lambda channel, message: {"status": "sent"})
    return TestClient(main.app)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_post_alert_replies_with_incident_id(client):
    r = client.post("/alerts", json=ALERT)
    assert r.status_code == 202
    body = r.json()
    assert isinstance(body["incident_id"], int)
    assert body["status"] == "processing"
    assert "root_cause" not in body          # the diagnosis is not in the reply


def test_background_task_stores_diagnosis(client):
    incident_id = client.post("/alerts", json=ALERT).json()["incident_id"]
    r = client.get(f"/incidents/{incident_id}")
    assert r.status_code == 200
    row = r.json()
    assert row["status"] == "done"
    assert row["root_cause"] == "cooling_failure"
    assert row["confidence"] == 0.9
    assert row["duration_sec"] is not None
    assert isinstance(row["evidence"], list)


def test_notification_sent_once_after_diagnosis(client, monkeypatch):
    sent = []
    monkeypatch.setattr(main, "send_notification",
                        lambda channel, message: sent.append(message))
    client.post("/alerts", json=ALERT)
    assert len(sent) == 1
    assert "cooling_failure" in sent[0]


def test_post_alert_rejects_bad_input(client):
    r = client.post("/alerts", json={"metric": "temp", "value": 92})
    assert r.status_code == 422


def test_incidents_lists_saved_report(client):
    client.post("/alerts", json=ALERT)
    r = client.get("/incidents")
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) == 1
    assert rows[0]["server_id"] == "srv-14"
    assert rows[0]["root_cause"] == "cooling_failure"
    assert rows[0]["status"] == "done"


def test_unknown_incident_returns_404(client):
    assert client.get("/incidents/9999").status_code == 404


def test_agent_failure_is_handled(client, monkeypatch):
    def boom(alert):
        raise RuntimeError("model down")
    monkeypatch.setattr(main, "run_triage", boom)
    incident_id = client.post(
        "/alerts", json={"server_id": "srv-1", "metric": "cpu", "value": 99}
    ).json()["incident_id"]
    row = client.get(f"/incidents/{incident_id}").json()
    assert row["status"] == "done"
    assert row["root_cause"] == "unknown"


def test_notification_failure_keeps_report(client, monkeypatch):
    def broken(channel, message):
        raise RuntimeError("discord down")
    monkeypatch.setattr(main, "send_notification", broken)
    incident_id = client.post("/alerts", json=ALERT).json()["incident_id"]
    row = client.get(f"/incidents/{incident_id}").json()
    assert row["root_cause"] == "cooling_failure"
