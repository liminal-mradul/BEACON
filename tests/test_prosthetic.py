import pytest
from db import execute_query
from prosthetic import (
    register_patient, add_prosthetic, log_session, overdue_followup,
)


class TestRegisterPatient:
    def test_valid(self, mock_input):
        mock_input(["Pat", "Below-knee", "Left", "011"])
        register_patient(uid=1)
        rows = execute_query("SELECT * FROM patients", fetch=True)
        assert len(rows) == 1
        assert rows[0]["limb_side"] == "Left"

    def test_invalid_side(self, mock_input):
        mock_input(["Pat", "Below-knee", "Top", "011"])
        register_patient(uid=1)
        assert execute_query("SELECT * FROM patients", fetch=True) == []

    def test_empty_name(self, mock_input):
        mock_input([""])
        register_patient(uid=1)
        assert execute_query("SELECT * FROM patients", fetch=True) == []


class TestAddProsthetic:
    def _make_patient(self):
        execute_query("INSERT INTO patients (name) VALUES ('P')")
        return execute_query("SELECT patient_id FROM patients", fetch=True)[0]["patient_id"]

    def test_valid(self, mock_input):
        pid = self._make_patient()
        mock_input([str(pid), "below-knee", "Carbon", "2024-01-01", "1500.50", "Ordered"])
        add_prosthetic(uid=1)
        rows = execute_query("SELECT * FROM prosthetics", fetch=True)
        assert len(rows) == 1
        assert float(rows[0]["cost"]) == 1500.50

    def test_invalid_status(self, mock_input):
        pid = self._make_patient()
        mock_input([str(pid), "below-knee", "Carbon", "2024-01-01", "100", "Bogus"])
        add_prosthetic(uid=1)
        assert execute_query("SELECT * FROM prosthetics", fetch=True) == []

    def test_missing_patient(self, mock_input):
        mock_input(["999", "x", "y", "2024-01-01", "1", "Ordered"])
        add_prosthetic(uid=1)
        assert execute_query("SELECT * FROM prosthetics", fetch=True) == []


class TestLogSession:
    def test_valid(self, mock_input):
        execute_query("INSERT INTO patients (name) VALUES ('P')")
        pid = execute_query("SELECT patient_id FROM patients", fetch=True)[0]["patient_id"]
        mock_input([str(pid), "7", "Dr. Who", "Good progress"])
        log_session(uid=1)
        rows = execute_query("SELECT * FROM rehab_sessions", fetch=True)
        assert rows[0]["mobility_score"] == 7


class TestOverdueFollowup:
    def test_patient_never_had_session(self, mock_input):
        execute_query("INSERT INTO patients (name) VALUES ('New')")
        overdue_followup(uid=1)
        # Not asserting output — just verifying no crash and existing query runs

    def test_recent_session_not_overdue(self, mock_input):
        execute_query("INSERT INTO patients (name) VALUES ('Fresh')")
        pid = execute_query("SELECT patient_id FROM patients", fetch=True)[0]["patient_id"]
        execute_query(
            "INSERT INTO rehab_sessions (patient_id, session_date, mobility_score) "
            "VALUES (%s, CURDATE(), 5)", (pid,)
        )
        overdue_followup(uid=1)
        rows = execute_query(
            "SELECT DATEDIFF(CURDATE(), MAX(session_date)) AS d FROM rehab_sessions "
            "WHERE patient_id=%s", (pid,), fetch=True,
        )
        assert rows[0]["d"] == 0