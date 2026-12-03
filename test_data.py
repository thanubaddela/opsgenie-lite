"""Checks on Person 1's generated data (run python generate_data.py first)."""
import os, sqlite3, pytest
from tools import DB_PATH
pytestmark = pytest.mark.skipif(not os.path.exists(DB_PATH), reason="run generate_data.py first")

CAUSES = {"cooling_failure", "runaway_process", "disk_degradation", "network_congestion", "memory_leak"}


def _con():
    c = sqlite3.connect(DB_PATH); c.row_factory = sqlite3.Row; return c


def test_row_counts():
    c = _con()
    assert c.execute("select count(*) from alerts").fetchone()[0] >= 200
    assert c.execute("select count(*) from incidents").fetchone()[0] == 40
    assert c.execute("select count(*) from server_status").fetchone()[0] == 10


def test_every_cause_has_a_current_server():
    c = _con(); current = set()
    for (sid,) in c.execute("select server_id from server_status"):
        t = c.execute("select max(timestamp) from alerts where server_id=?", (sid,)).fetchone()[0]
        causes = {r[0] for r in c.execute("select true_cause from alerts where server_id=? and timestamp=?", (sid, t))}
        current |= causes
    assert CAUSES <= current


def test_history_covers_all_causes():
    c = _con()
    assert {r[0] for r in c.execute("select root_cause from incidents")} == CAUSES
