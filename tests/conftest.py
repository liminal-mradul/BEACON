"""Shared fixtures: session-scoped schema setup, per-test data cleanup,
and helpers for mocking input() and seeding rows."""
import re
import sys
import os
import pytest
import mysql.connector

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from mydb import TABLES  # noqa: E402

MYSQL_ROOT = {"host": "localhost", "user": "root", "password": "MAC-1313"}
TEST_DB = "beacon_test"

def _table_names():
    names = []
    for stmt in TABLES:
        m = re.search(r"CREATE TABLE (?:IF NOT EXISTS )?(\w+)", stmt)
        if m:
            names.append(m.group(1))
    return names

TABLE_NAMES = _table_names()


@pytest.fixture(scope="session", autouse=True)
def _setup_test_db():
    conn = mysql.connector.connect(**MYSQL_ROOT)
    cur = conn.cursor()
    cur.execute(f"DROP DATABASE IF EXISTS {TEST_DB}")
    cur.execute(f"CREATE DATABASE {TEST_DB}")
    cur.execute(f"USE {TEST_DB}")
    for stmt in TABLES:
        cur.execute(stmt)
    conn.commit()
    cur.close()
    conn.close()

    import db as _db
    _db.DB_CONFIG["database"] = TEST_DB

    yield

    conn = mysql.connector.connect(**MYSQL_ROOT)
    cur = conn.cursor()
    cur.execute(f"DROP DATABASE IF EXISTS {TEST_DB}")
    conn.commit()
    cur.close()
    conn.close()


@pytest.fixture(autouse=True)
def _clean_tables(_setup_test_db):
    conn = mysql.connector.connect(**MYSQL_ROOT, database=TEST_DB)
    cur = conn.cursor()
    cur.execute("SET FOREIGN_KEY_CHECKS=0")
    for t in TABLE_NAMES:
        cur.execute(f"TRUNCATE TABLE {t}")
    cur.execute("SET FOREIGN_KEY_CHECKS=1")
    conn.commit()
    cur.close()
    conn.close()
    yield


@pytest.fixture
def db_conn():
    conn = mysql.connector.connect(**MYSQL_ROOT, database=TEST_DB)
    conn.autocommit = True
    yield conn
    conn.close()


@pytest.fixture
def mock_input(monkeypatch):
    """Usage: mock_input(["1", "John", "30"]) — each call to input() pops one."""
    def _apply(answers):
        it = iter(answers)
        def fake(_prompt=""):
            try:
                return next(it)
            except StopIteration:
                raise RuntimeError("mock_input ran out of answers")
        monkeypatch.setattr("builtins.input", fake)
    return _apply


@pytest.fixture
def seed_basic(db_conn):
    """Insert 1 user+hospital, 1 user+donating_body, and 1 inventory row."""
    cur = db_conn.cursor()

    cur.execute("INSERT INTO users (username, password, role) VALUES ('h1','x','hospital')")
    hu = cur.lastrowid
    cur.execute(
        "INSERT INTO hospitals (name, city, contact, user_id) VALUES ('City Hospital','Metropolis','011','{}')".format(hu)
    )
    hid = cur.lastrowid

    cur.execute("INSERT INTO users (username, password, role) VALUES ('b1','x','donor')")
    bu = cur.lastrowid
    cur.execute(
        "INSERT INTO donating_bodies (name, type, city, contact, user_id) VALUES ('Life Savers','NGO','Metropolis','011','{}')".format(bu)
    )
    bid = cur.lastrowid

    cur.execute(
        "INSERT INTO inventory (item_name, category, blood_group, quantity) "
        "VALUES ('O+ Blood Unit','Blood','O+',20)"
    )
    iid = cur.lastrowid
    cur.close()
    return {"hu": hu, "hid": hid, "bu": bu, "bid": bid, "iid": iid}