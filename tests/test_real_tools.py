import os, pytest
pytest.importorskip("tools")
from tools import DB_PATH
pytestmark = pytest.mark.skipif(not os.path.exists(DB_PATH), reason="run generate_data.py first")
from tools_real import REAL_TOOLS

T = {t.name: t for t in REAL_TOOLS}

def test_tool_names():
    assert set(T) == {"get_server_status", "get_recent_alerts", "query_incident_history", "send_notification"}

def test_status_and_unknown():
    assert "temp_c" in T["get_server_status"].invoke({"server_id": "srv-02"})
    assert "error" in T["get_server_status"].invoke({"server_id": "srv-99"})

def test_history_matches_cause():
    r = T["query_incident_history"].invoke({"symptoms": "high temperature, high CPU usage, reduced performance", "limit": 3})
    assert r and r[0]["root_cause"] == "cooling_failure"
