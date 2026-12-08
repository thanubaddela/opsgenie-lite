"""API tests. The agent and the Discord webhook are mocked,
so these tests need no LLM key and send no real messages."""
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


def test_post_alert_returns_diagnosis(client):
    r = client.post("/alerts",
                    json={"server_id": "srv-14", "metric": "temp", "value": 92})
    assert r.status_code == 200
    body = r.json()
    assert body["root_cause"] == "cooling_failure"
    assert "duration_sec" in body


def test_post_alert_rejects_bad_input(client):
    r = client.post("/alerts", json={"metric": "temp", "value": 92})
    assert r.status_code == 422


def test_incidents_lists_saved_report(client):
    client.post("/alerts",
                json={"server_id": "srv-14", "metric": "temp", "value": 92})
    r = client.get("/incidents")
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) == 1
    assert rows[0]["server_id"] == "srv-14"
    assert rows[0]["root_cause"] == "cooling_failure"
    assert isinstance(rows[0]["evidence"], list)


def test_agent_failure_is_handled(client, monkeypatch):
    def boom(alert):
        raise RuntimeError("model down")
    monkeypatch.setattr(main, "run_triage", boom)
    r = client.post("/alerts",
                    json={"server_id": "srv-1", "metric": "cpu", "value": 99})
    assert r.status_code == 200
    assert r.json()["root_cause"] == "unknown"
