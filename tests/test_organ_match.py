import pytest
from db import execute_query
from organ_match import register_donor, register_recipient, confirm_match, reverse_match


class TestRegisterDonor:
    def test_via_hospital(self, seed_basic, mock_input):
        mock_input([
            "1", str(seed_basic["hid"]),  # source + hospital id
            "John Doe", "30", "O+", "Heart", "Metropolis", "011-9999",
        ])
        register_donor(uid=1)
        rows = execute_query("SELECT * FROM donors WHERE name='John Doe'", fetch=True)
        assert len(rows) == 1
        assert rows[0]["source_type"] == "Hospital"
        assert rows[0]["source_hospital_id"] == seed_basic["hid"]
        assert rows[0]["source_body_id"] is None

    def test_via_institution(self, seed_basic, mock_input):
        mock_input([
            "2", str(seed_basic["bid"]),
            "Jane", "25", "A+", "Liver", "Metropolis", "011",
        ])
        register_donor(uid=1)
        rows = execute_query("SELECT * FROM donors WHERE name='Jane'", fetch=True)
        assert rows[0]["source_type"] == "Institution"
        assert rows[0]["source_body_id"] == seed_basic["bid"]

    def test_nonexistent_hospital_aborts(self, seed_basic, mock_input):
        mock_input(["1", "999999"])
        register_donor(uid=1)
        assert execute_query("SELECT * FROM donors", fetch=True) == []

    def test_invalid_blood_group_aborts(self, seed_basic, mock_input):
        mock_input([
            "1", str(seed_basic["hid"]),
            "Bad BG", "30", "Z+", "Heart", "C", "0",
        ])
        register_donor(uid=1)
        assert execute_query("SELECT * FROM donors", fetch=True) == []


class TestRegisterRecipient:
    def test_valid(self, seed_basic, mock_input):
        mock_input(["Rec", "40", "O+", "Heart", "8", "2024-01-01", "Metropolis", "011"])
        register_recipient(uid=1)
        rows = execute_query("SELECT * FROM recipients", fetch=True)
        assert len(rows) == 1
        assert rows[0]["status"] == "Waiting"

    def test_empty_name_aborts(self, seed_basic, mock_input):
        mock_input([""])
        register_recipient(uid=1)
        assert execute_query("SELECT * FROM recipients", fetch=True) == []


class TestConfirmAndReverseMatch:
    def _seed_donor_and_recipient(self, seed_basic):
        execute_query(
            "INSERT INTO donors (name, age, blood_group, organ, source_type, source_hospital_id) "
            "VALUES ('D', 30, 'O-', 'Heart', 'Hospital', %s)",
            (seed_basic["hid"],),
        )
        execute_query(
            "INSERT INTO recipients (name, age, blood_group, organ, urgency_score, waiting_since) "
            "VALUES ('R', 40, 'O-', 'Heart', 5, '2024-01-01')"
        )

    def test_confirm_match_updates_both(self, seed_basic, mock_input):
        self._seed_donor_and_recipient(seed_basic)
        mock_input(["1", "1"])  # donor 1, recipient 1
        confirm_match(uid=1)
        d = execute_query("SELECT available FROM donors WHERE donor_id=1", fetch=True)
        r = execute_query("SELECT status FROM recipients WHERE recipient_id=1", fetch=True)
        m = execute_query("SELECT status FROM matches", fetch=True)
        assert d[0]["available"] == 0
        assert r[0]["status"] == "Matched"
        assert m[0]["status"] == "Active"

    def test_confirm_unavailable_donor_no_match(self, seed_basic, mock_input):
        self._seed_donor_and_recipient(seed_basic)
        execute_query("UPDATE donors SET available=FALSE WHERE donor_id=1")
        mock_input(["1", "1"])
        confirm_match(uid=1)
        assert execute_query("SELECT * FROM matches", fetch=True) == []

    def test_reverse_match_restores(self, seed_basic, mock_input):
        self._seed_donor_and_recipient(seed_basic)
        mock_input(["1", "1"])
        confirm_match(uid=1)
        mock_input(["1"])  # match id
        reverse_match(uid=1)
        d = execute_query("SELECT available FROM donors WHERE donor_id=1", fetch=True)
        r = execute_query("SELECT status FROM recipients WHERE recipient_id=1", fetch=True)
        m = execute_query("SELECT status FROM matches", fetch=True)
        assert d[0]["available"] == 1
        assert r[0]["status"] == "Waiting"
        assert m[0]["status"] == "Reversed"

    def test_reverse_nonexistent_match_noop(self, seed_basic, mock_input):
        mock_input(["999"])
        reverse_match(uid=1)
        assert execute_query("SELECT * FROM matches", fetch=True) == []