import pytest
import mysql.connector


def _expect_fail(db_conn, sql, params=()):
    with pytest.raises(mysql.connector.Error):
        db_conn.cursor().execute(sql, params)


class TestUserConstraints:
    def test_invalid_role_rejected(self, db_conn):
        _expect_fail(
            db_conn,
            "INSERT INTO users (username, password, role) VALUES (%s,%s,%s)",
            ("x", "y", "superuser"),
        )

    def test_duplicate_username_rejected(self, db_conn):
        db_conn.cursor().execute(
            "INSERT INTO users (username, password, role) VALUES ('a','x','admin')"
        )
        _expect_fail(
            db_conn,
            "INSERT INTO users (username, password, role) VALUES ('a','y','admin')",
        )


class TestDonorConstraints:
    def test_age_under_18_rejected(self, db_conn, seed_basic):
        _expect_fail(
            db_conn,
            "INSERT INTO donors "
            "(name, age, blood_group, organ, source_type, source_hospital_id) "
            "VALUES ('D', 17, 'O+', 'Heart', 'Hospital', %s)",
            (seed_basic["hid"],),
        )

    def test_hospital_source_needs_hospital_id(self, db_conn, seed_basic):
        _expect_fail(
            db_conn,
            "INSERT INTO donors (name, age, blood_group, organ, source_type) "
            "VALUES ('D', 30, 'O+', 'Heart', 'Hospital')",
        )

    def test_institution_source_needs_body_id(self, db_conn, seed_basic):
        _expect_fail(
            db_conn,
            "INSERT INTO donors (name, age, blood_group, organ, source_type) "
            "VALUES ('D', 30, 'O+', 'Heart', 'Institution')",
        )

    def test_both_ids_set_rejected(self, db_conn, seed_basic):
        _expect_fail(
            db_conn,
            "INSERT INTO donors "
            "(name, age, blood_group, organ, source_type, source_hospital_id, source_body_id) "
            "VALUES ('D', 30, 'O+', 'Heart', 'Hospital', %s, %s)",
            (seed_basic["hid"], seed_basic["bid"]),
        )

    def test_valid_hospital_donor_accepted(self, db_conn, seed_basic):
        db_conn.cursor().execute(
            "INSERT INTO donors "
            "(name, age, blood_group, organ, source_type, source_hospital_id) "
            "VALUES ('D', 30, 'O+', 'Heart', 'Hospital', %s)",
            (seed_basic["hid"],),
        )

    def test_valid_institution_donor_accepted(self, db_conn, seed_basic):
        db_conn.cursor().execute(
            "INSERT INTO donors "
            "(name, age, blood_group, organ, source_type, source_body_id) "
            "VALUES ('D', 30, 'O+', 'Heart', 'Institution', %s)",
            (seed_basic["bid"],),
        )


class TestRecipientConstraints:
    def test_urgency_zero_rejected(self, db_conn):
        _expect_fail(
            db_conn,
            "INSERT INTO recipients "
            "(name, age, blood_group, organ, urgency_score, waiting_since) "
            "VALUES ('R', 30, 'O+', 'Heart', 0, '2024-01-01')",
        )

    def test_urgency_eleven_rejected(self, db_conn):
        _expect_fail(
            db_conn,
            "INSERT INTO recipients "
            "(name, age, blood_group, organ, urgency_score, waiting_since) "
            "VALUES ('R', 30, 'O+', 'Heart', 11, '2024-01-01')",
        )

    def test_invalid_status_rejected(self, db_conn):
        _expect_fail(
            db_conn,
            "INSERT INTO recipients "
            "(name, age, blood_group, organ, urgency_score, waiting_since, status) "
            "VALUES ('R', 30, 'O+', 'Heart', 5, '2024-01-01', 'Bogus')",
        )


class TestInventoryConstraints:
    def test_invalid_category_rejected(self, db_conn):
        _expect_fail(
            db_conn,
            "INSERT INTO inventory (item_name, category, quantity) VALUES ('X','Other',1)",
        )


class TestProstheticConstraints:
    def test_invalid_status_rejected(self, db_conn):
        db_conn.cursor().execute(
            "INSERT INTO patients (name) VALUES ('P')"
        )
        pid = db_conn.cursor().lastrowid
        _expect_fail(
            db_conn,
            "INSERT INTO prosthetics (patient_id, type, status) VALUES (%s,'Below','Weird')",
            (pid,),
        )


class TestDonationApplicationConstraints:
    def test_blood_missing_body_rejected(self, db_conn, seed_basic):
        _expect_fail(
            db_conn,
            "INSERT INTO donation_applications "
            "(referring_hospital_id, donation_type) "
            "VALUES (%s, 'Blood')",
            (seed_basic["hid"],),
        )

    def test_blood_missing_referring_rejected(self, db_conn, seed_basic):
        _expect_fail(
            db_conn,
            "INSERT INTO donation_applications (body_id, donation_type) VALUES (%s, 'Blood')",
            (seed_basic["bid"],),
        )

    def test_blood_full_valid(self, db_conn, seed_basic):
        db_conn.cursor().execute(
            "INSERT INTO donation_applications "
            "(body_id, referring_hospital_id, donation_type) "
            "VALUES (%s, %s, 'Blood')",
            (seed_basic["bid"], seed_basic["hid"]),
        )

    def test_organ_missing_referring_rejected(self, db_conn, seed_basic):
        _expect_fail(
            db_conn,
            "INSERT INTO donation_applications (body_id, donation_type) "
            "VALUES (%s, 'Organ')",
            (seed_basic["bid"],),
        )

    def test_organ_valid_body_route(self, db_conn, seed_basic):
        db_conn.cursor().execute(
            "INSERT INTO donation_applications "
            "(body_id, referring_hospital_id, donation_type) "
            "VALUES (%s, %s, 'Organ')",
            (seed_basic["bid"], seed_basic["hid"]),
        )

    def test_prosthetic_any_route(self, db_conn, seed_basic):
        db_conn.cursor().execute(
            "INSERT INTO donation_applications (body_id, donation_type) "
            "VALUES (%s, 'Prosthetic')",
            (seed_basic["bid"],),
        )