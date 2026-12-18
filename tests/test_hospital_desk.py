import os
import pytest
from db import execute_query
from hospital_desk import (
    place_request, fulfil_request, push_recent, pop_recent,
    recent_requests_stack, export_history,
)


def _seed_pending_request(seed_basic, qty=5, tier="Urgent"):
    return execute_query(
        "INSERT INTO requests (hospital_id, item_id, quantity, tier) "
        "VALUES (%s, %s, %s, %s)",
        (seed_basic["hid"], seed_basic["iid"], qty, tier),
    )


class TestPlaceRequest:
    def test_valid(self, seed_basic, mock_input):
        mock_input([
            str(seed_basic["hid"]),
            str(seed_basic["iid"]),
            "3", "2",           # qty=3, tier=Urgent
        ])
        place_request(uid=1)
        rows = execute_query("SELECT * FROM requests", fetch=True)
        assert len(rows) == 1
        assert rows[0]["tier"] == "Urgent"
        assert rows[0]["status"] == "Pending"


class TestFulfilRequest:
    def test_valid_fulfil(self, seed_basic, mock_input):
        rid = _seed_pending_request(seed_basic, qty=5)
        mock_input([str(rid)])
        fulfil_request(uid=1)
        req = execute_query("SELECT status FROM requests WHERE request_id=%s", (rid,), fetch=True)
        inv = execute_query(
            "SELECT quantity FROM inventory WHERE item_id=%s", (seed_basic["iid"],), fetch=True
        )
        assert req[0]["status"] == "Fulfilled"
        assert inv[0]["quantity"] == 15

    def test_insufficient_stock_no_change(self, seed_basic, mock_input):
        rid = _seed_pending_request(seed_basic, qty=999)
        mock_input([str(rid)])
        fulfil_request(uid=1)
        req = execute_query("SELECT status FROM requests WHERE request_id=%s", (rid,), fetch=True)
        assert req[0]["status"] == "Pending"

    def test_already_fulfilled_noop(self, seed_basic, mock_input):
        rid = _seed_pending_request(seed_basic, qty=5)
        execute_query("UPDATE requests SET status='Fulfilled' WHERE request_id=%s", (rid,))
        mock_input([str(rid)])
        fulfil_request(uid=1)
        inv = execute_query(
            "SELECT quantity FROM inventory WHERE item_id=%s", (seed_basic["iid"],), fetch=True
        )
        assert inv[0]["quantity"] == 20  # unchanged


class TestStack:
    def test_push_pop(self):
        recent_requests_stack.clear()
        push_recent(1); push_recent(2); push_recent(3)
        assert recent_requests_stack == [1, 2, 3]
        assert pop_recent() == 3
        assert pop_recent() == 2
        assert pop_recent() == 1
        assert pop_recent() is None

    def test_caps_at_10(self):
        recent_requests_stack.clear()
        for i in range(15):
            push_recent(i)
        assert len(recent_requests_stack) == 10
        assert recent_requests_stack[0] == 5  # 0..4 dropped


class TestExportHistory:
    def test_csv_written(self, seed_basic, tmp_path, monkeypatch):
        _seed_pending_request(seed_basic)
        monkeypatch.chdir(tmp_path)
        export_history(uid=1)
        f = tmp_path / "request_history.csv"
        assert f.exists()
        content = f.read_text()
        assert "id,hospital,item,qty,tier,status,time" in content