import pytest
from db import execute_query
from donation_intake import (
    submit_application, approve_application, purge_application, move_to_next,
)


class TestSubmitApplication:
    def test_blood_valid(self, seed_basic, mock_input):
        mock_input([
            "1",                          # blood
            str(seed_basic["hid"]),       # referring
            str(seed_basic["bid"]),       # body
            "Donation drive", "7",
        ])
        submit_application(uid=1)
        rows = execute_query(
            "SELECT * FROM donation_applications WHERE donation_type='Blood'",
            fetch=True,
        )
        assert len(rows) == 1
        assert rows[0]["body_id"] == seed_basic["bid"]
        assert rows[0]["referring_hospital_id"] == seed_basic["hid"]

    def test_organ_via_institution(self, seed_basic, mock_input):
        mock_input([
            "2",                          # organ
            "1",                          # institution submits
            str(seed_basic["bid"]),
            str(seed_basic["hid"]),       # referring
            "Heart donation", "9",
        ])
        submit_application(uid=1)
        rows = execute_query(
            "SELECT * FROM donation_applications WHERE donation_type='Organ'",
            fetch=True,
        )
        assert len(rows) == 1
        assert rows[0]["body_id"] == seed_basic["bid"]

    def test_organ_via_hospital(self, seed_basic, mock_input):
        mock_input([
            "2", "2", str(seed_basic["hid"]), str(seed_basic["hid"]),
            "Hospital organ donation", "8",
        ])
        submit_application(uid=1)
        rows = execute_query(
            "SELECT * FROM donation_applications WHERE donation_type='Organ'",
            fetch=True,
        )
        assert rows[0]["submitting_hospital_id"] == seed_basic["hid"]


def _seed_pending_blood(seed_basic):
    execute_query(
        "INSERT INTO donation_applications "
        "(body_id, referring_hospital_id, donation_type, urgency_score) "
        "VALUES (%s, %s, 'Blood', 5)",
        (seed_basic["bid"], seed_basic["hid"]),
    )
    return execute_query(
        "SELECT application_id FROM donation_applications WHERE status='Pending'",
        fetch=True,
    )[0]["application_id"]


class TestApproveApplication:
    def test_approve_blood_updates_inventory(self, seed_basic, mock_input):
        aid = _seed_pending_blood(seed_basic)
        mock_input([str(aid), "O+", "5"])
        approve_application(uid=1)
        inv = execute_query(
            "SELECT quantity FROM inventory WHERE item_name='O+ Blood Unit'",
            fetch=True,
        )
        assert inv[0]["quantity"] == 25  # 20 + 5

    def test_approve_blood_creates_new_item(self, seed_basic, mock_input):
        aid = _seed_pending_blood(seed_basic)
        mock_input([str(aid), "AB-", "3"])
        approve_application(uid=1)
        inv = execute_query(
            "SELECT quantity FROM inventory WHERE item_name='AB- Blood Unit'",
            fetch=True,
        )
        assert inv and inv[0]["quantity"] == 3

    def test_approve_non_pending_refused(self, seed_basic, mock_input):
        aid = _seed_pending_blood(seed_basic)
        execute_query("UPDATE donation_applications SET status='Purged' WHERE application_id=%s", (aid,))
        mock_input([str(aid)])
        approve_application(uid=1)
        row = execute_query(
            "SELECT status FROM donation_applications WHERE application_id=%s",
            (aid,), fetch=True,
        )
        assert row[0]["status"] == "Purged"

    def test_approve_organ_creates_donor(self, seed_basic, mock_input):
        execute_query(
            "INSERT INTO donation_applications "
            "(body_id, referring_hospital_id, donation_type) "
            "VALUES (%s, %s, 'Organ')",
            (seed_basic["bid"], seed_basic["hid"]),
        )
        aid = execute_query(
            "SELECT application_id FROM donation_applications", fetch=True
        )[0]["application_id"]
        mock_input([str(aid), "Donor X", "35", "A+", "Heart", "City", "011"])
        approve_application(uid=1)
        donors = execute_query("SELECT * FROM donors WHERE name='Donor X'", fetch=True)
        assert len(donors) == 1
        assert donors[0]["source_body_id"] == seed_basic["bid"]


class TestPurgeAndMove:
    def test_purge_pending(self, seed_basic, mock_input):
        aid = _seed_pending_blood(seed_basic)
        mock_input([str(aid)])
        purge_application(uid=1)
        row = execute_query(
            "SELECT status FROM donation_applications WHERE application_id=%s",
            (aid,), fetch=True,
        )
        assert row[0]["status"] == "Purged"

    def test_purge_non_pending_refused(self, seed_basic, mock_input):
        aid = _seed_pending_blood(seed_basic)
        execute_query("UPDATE donation_applications SET status='Approved' WHERE application_id=%s", (aid,))
        mock_input([str(aid)])
        purge_application(uid=1)
        row = execute_query(
            "SELECT status FROM donation_applications WHERE application_id=%s",
            (aid,), fetch=True,
        )
        assert row[0]["status"] == "Approved"

    def test_move_increases_urgency(self, seed_basic, mock_input):
        aid = _seed_pending_blood(seed_basic)
        mock_input([str(aid)])
        move_to_next(uid=1)
        row = execute_query(
            "SELECT urgency_score, status FROM donation_applications WHERE application_id=%s",
            (aid,), fetch=True,
        )
        assert row[0]["urgency_score"] == 7  # 5 + 2
        assert row[0]["status"] == "Moved"

    def test_move_caps_at_10(self, seed_basic, mock_input):
        execute_query(
            "INSERT INTO donation_applications "
            "(body_id, referring_hospital_id, donation_type, urgency_score) "
            "VALUES (%s, %s, 'Blood', 9)",
            (seed_basic["bid"], seed_basic["hid"]),
        )
        aid = execute_query(
            "SELECT application_id FROM donation_applications", fetch=True
        )[0]["application_id"]
        mock_input([str(aid)])
        move_to_next(uid=1)
        row = execute_query(
            "SELECT urgency_score FROM donation_applications WHERE application_id=%s",
            (aid,), fetch=True,
        )
        assert row[0]["urgency_score"] == 10