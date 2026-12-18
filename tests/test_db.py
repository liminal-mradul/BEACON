import pytest
from db import execute_query, get_connection


def test_get_connection_returns_live_connection():
    c = get_connection()
    assert c is not None
    assert c.is_connected()
    c.close()


def test_fetch_returns_list_of_dicts(seed_basic):
    rows = execute_query("SELECT 1 AS x", fetch=True)
    assert isinstance(rows, list), f"expected list, got {type(rows)}"
    assert rows == [{"x": 1}]


def test_fetch_multiple_rows(seed_basic):
    rows = execute_query("SELECT username FROM users", fetch=True)
    assert len(rows) == 2
    assert all("username" in r for r in rows)


def test_fetch_empty_result(seed_basic):
    rows = execute_query("SELECT * FROM users WHERE username='__none__'", fetch=True)
    assert rows == []


def test_insert_returns_lastrowid(seed_basic):
    new_id = execute_query(
        "INSERT INTO users (username, password, role) VALUES ('z','x','admin')"
    )
    assert isinstance(new_id, int) and new_id > 0


def test_params_prevent_injection(seed_basic):
    # classic injection payload — should be treated literally, find nothing
    rows = execute_query(
        "SELECT * FROM users WHERE username=%s",
        ("admin' OR '1'='1",),
        fetch=True,
    )
    assert rows == []


def test_bad_sql_returns_none(seed_basic):
    assert execute_query("SELECT * FROM no_such_table", fetch=True) is None