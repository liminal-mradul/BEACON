import pytest
from db import execute_query
from utils import simple_hash
import main as mainmod


def _seed_user(username, password, role="admin"):
    execute_query(
        "INSERT INTO users (username, password, role) VALUES (%s, %s, %s)",
        (username, simple_hash(password), role),
    )


class TestLogin:
    def test_correct_credentials_return_user(self, mock_input):
        _seed_user("alice", "pw123", "admin")
        mock_input(["alice", "pw123"])
        user = mainmod.login()
        assert user is not None
        assert user["role"] == "admin"
        assert "user_id" in user

    def test_wrong_password_returns_none(self, mock_input):
        _seed_user("alice", "pw123")
        mock_input(["alice", "wrong"])
        assert mainmod.login() is None

    def test_missing_fields_rejected(self, mock_input):
        _seed_user("alice", "pw123")
        mock_input(["", "pw123"])
        assert mainmod.login() is None
        mock_input(["alice", ""])
        assert mainmod.login() is None

    def test_failed_attempt_increments_counter(self, mock_input):
        _seed_user("alice", "pw123")
        mock_input(["alice", "wrong"])
        mainmod.login()
        row = execute_query(
            "SELECT failed_attempts FROM users WHERE username='alice'",
            fetch=True,
        )
        assert row[0]["failed_attempts"] == 1

    def test_lockout_after_max_attempts(self, mock_input):
        _seed_user("alice", "pw123")
        for _ in range(mainmod.MAX_ATTEMPTS):
            mock_input(["alice", "wrong"])
            mainmod.login()
        row = execute_query(
            "SELECT locked FROM users WHERE username='alice'",
            fetch=True,
        )
        assert row[0]["locked"] == 1

    def test_locked_user_rejected_even_with_correct_password(self, mock_input):
        _seed_user("alice", "pw123")
        execute_query("UPDATE users SET locked=1 WHERE username='alice'")
        mock_input(["alice", "pw123"])
        assert mainmod.login() is None

    def test_success_resets_attempts(self, mock_input):
        _seed_user("alice", "pw123")
        execute_query("UPDATE users SET failed_attempts=2 WHERE username='alice'")
        mock_input(["alice", "pw123"])
        mainmod.login()
        row = execute_query(
            "SELECT failed_attempts FROM users WHERE username='alice'", fetch=True
        )
        assert row[0]["failed_attempts"] == 0

    def test_unknown_user_returns_none_no_crash(self, mock_input):
        mock_input(["ghost", "anything"])
        assert mainmod.login() is None

    def test_audit_log_entry_on_success(self, mock_input):
        _seed_user("alice", "pw123")
        mock_input(["alice", "pw123"])
        mainmod.login()
        rows = execute_query(
            "SELECT action FROM audit_log WHERE action='Login successful'",
            fetch=True,
        )
        assert len(rows) == 1