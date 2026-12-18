import mysql.connector
from mysql.connector import Error

ROOT_PASSWORD = "MAC-1313"

TABLES = [
    """CREATE TABLE IF NOT EXISTS users (
        user_id INT AUTO_INCREMENT PRIMARY KEY,
        username VARCHAR(50) UNIQUE NOT NULL,
        password VARCHAR(64) NOT NULL,
        role VARCHAR(15) NOT NULL CHECK (role IN ('admin', 'coordinator', 'hospital', 'donor')),
        failed_attempts INT DEFAULT 0,
        locked BOOLEAN DEFAULT FALSE
    )""",
    """CREATE TABLE IF NOT EXISTS hospitals (
        hospital_id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(100) NOT NULL,
        city VARCHAR(50),
        contact VARCHAR(20),
        user_id INT,
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    )""",
    """CREATE TABLE IF NOT EXISTS donating_bodies (
        body_id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(100) NOT NULL,
        type VARCHAR(50),
        city VARCHAR(50),
        contact VARCHAR(20),
        user_id INT,
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    )""",
    """CREATE TABLE IF NOT EXISTS donors (
        donor_id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(100) NOT NULL,
        age INT CHECK (age >= 18),
        blood_group VARCHAR(5) NOT NULL,
        organ VARCHAR(50) NOT NULL,
        city VARCHAR(50),
        contact VARCHAR(20),
        available BOOLEAN DEFAULT TRUE,
        source_type VARCHAR(20) NOT NULL CHECK (source_type IN ('Hospital', 'Institution')),
        source_hospital_id INT NULL,
        source_body_id INT NULL,
        registered_on DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (source_hospital_id) REFERENCES hospitals(hospital_id),
        FOREIGN KEY (source_body_id) REFERENCES donating_bodies(body_id),
        CONSTRAINT chk_donor_source CHECK (
            (source_type='Hospital'    AND source_hospital_id IS NOT NULL AND source_body_id IS NULL) OR
            (source_type='Institution' AND source_body_id IS NOT NULL AND source_hospital_id IS NULL)
        )
    )""",
    """CREATE TABLE IF NOT EXISTS recipients (
        recipient_id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(100) NOT NULL,
        age INT,
        blood_group VARCHAR(5) NOT NULL,
        organ VARCHAR(50) NOT NULL,
        urgency_score INT CHECK (urgency_score BETWEEN 1 AND 10),
        waiting_since DATE NOT NULL,
        city VARCHAR(50),
        contact VARCHAR(20),
        status VARCHAR(20) DEFAULT 'Waiting' CHECK (status IN ('Waiting','Matched','Transplanted'))
    )""",
    """CREATE TABLE IF NOT EXISTS matches (
        match_id INT AUTO_INCREMENT PRIMARY KEY,
        donor_id INT,
        recipient_id INT,
        match_date DATETIME DEFAULT CURRENT_TIMESTAMP,
        status VARCHAR(20) DEFAULT 'Active' CHECK (status IN ('Active','Reversed')),
        FOREIGN KEY (donor_id) REFERENCES donors(donor_id),
        FOREIGN KEY (recipient_id) REFERENCES recipients(recipient_id)
    )""",
    """CREATE TABLE IF NOT EXISTS patients (
        patient_id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(100) NOT NULL,
        amputation_type VARCHAR(50),
        limb_side VARCHAR(10) CHECK (limb_side IN ('Left','Right','Both')),
        contact VARCHAR(20)
    )""",
    """CREATE TABLE IF NOT EXISTS prosthetics (
        prosthetic_id INT AUTO_INCREMENT PRIMARY KEY,
        patient_id INT,
        type VARCHAR(50),
        material VARCHAR(50),
        fitting_date DATE,
        cost DECIMAL(10,2),
        status VARCHAR(10) DEFAULT 'Ordered' CHECK (status IN ('Ordered','Measured','Fitted','In-Repair')),
        FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
    )""",
    """CREATE TABLE IF NOT EXISTS rehab_sessions (
        session_id INT AUTO_INCREMENT PRIMARY KEY,
        patient_id INT,
        session_date DATE NOT NULL,
        mobility_score INT CHECK (mobility_score BETWEEN 1 AND 10),
        therapist VARCHAR(100),
        remarks TEXT,
        FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
    )""",
    """CREATE TABLE IF NOT EXISTS inventory (
        item_id INT AUTO_INCREMENT PRIMARY KEY,
        item_name VARCHAR(100) NOT NULL,
        category VARCHAR(15) NOT NULL CHECK (category IN ('Blood','Prosthetic')),
        blood_group VARCHAR(5),
        quantity INT DEFAULT 0,
        threshold INT DEFAULT 5
    )""",
    """CREATE TABLE IF NOT EXISTS requests (
        request_id INT AUTO_INCREMENT PRIMARY KEY,
        hospital_id INT,
        item_id INT,
        quantity INT NOT NULL,
        tier VARCHAR(15) NOT NULL CHECK (tier IN ('Critical','Urgent','Routine')),
        request_time DATETIME DEFAULT CURRENT_TIMESTAMP,
        status VARCHAR(15) DEFAULT 'Pending' CHECK (status IN ('Pending','Fulfilled','Cancelled')),
        FOREIGN KEY (hospital_id) REFERENCES hospitals(hospital_id),
        FOREIGN KEY (item_id) REFERENCES inventory(item_id)
    )""",
    """CREATE TABLE IF NOT EXISTS donation_applications (
        application_id INT AUTO_INCREMENT PRIMARY KEY,
        body_id INT NULL,
        submitting_hospital_id INT NULL,
        referring_hospital_id INT NULL,
        donation_type VARCHAR(15) NOT NULL CHECK (donation_type IN ('Blood','Organ','Prosthetic')),
        details TEXT,
        urgency_score INT CHECK (urgency_score BETWEEN 1 AND 10),
        applied_on DATETIME DEFAULT CURRENT_TIMESTAMP,
        status VARCHAR(15) DEFAULT 'Pending' CHECK (status IN ('Pending','Approved','Purged','Moved')),
        FOREIGN KEY (body_id) REFERENCES donating_bodies(body_id),
        FOREIGN KEY (submitting_hospital_id) REFERENCES hospitals(hospital_id),
        FOREIGN KEY (referring_hospital_id) REFERENCES hospitals(hospital_id),
        CONSTRAINT chk_blood CHECK (
            donation_type <> 'Blood'
            OR (body_id IS NOT NULL AND referring_hospital_id IS NOT NULL)
        ),
        CONSTRAINT chk_organ CHECK (
            donation_type <> 'Organ'
            OR (
                (body_id IS NOT NULL OR submitting_hospital_id IS NOT NULL)
                AND referring_hospital_id IS NOT NULL
            )
        )
    )""",
    """CREATE TABLE IF NOT EXISTS audit_log (
        log_id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT,
        action VARCHAR(255) NOT NULL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    )""",
]

def simple_hash(pw, salt="beacon"):
    text = salt + pw + pw[::-1]
    total = 8191
    for i, ch in enumerate(text, start=1):
        total = (total * 31) + (ord(ch) * i)
        total = total % 1000000007
    chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    hash_code = ""
    for _ in range(8):
        hash_code += chars[total % len(chars)]
        total = total // 7 + 13
    return hash_code

def main():
    conn = None
    cur = None
    try:
        conn = mysql.connector.connect(host="localhost", user="root", password=ROOT_PASSWORD)
        cur = conn.cursor()

        cur.execute("CREATE DATABASE IF NOT EXISTS beacon")
        cur.execute("USE beacon")
        print("Database ready!!!")

        failed = 0
        for stmt in TABLES:
            try:
                cur.execute(stmt)
            except Error as e:
                failed += 1
                print(f"[table error] {e}")
        print(f"{len(TABLES) - failed}/{len(TABLES)} tables created")

        # --- seed users ---
        users = [
            ('admin',       'admin123', 'admin'),
            ('coordinator', 'coord123', 'coordinator'),
            ('hospital1',   'hosp123',  'hospital'),
            ('donor1',      'donor123', 'donor'),
        ]
        for u, p, r in users:
            cur.execute("SELECT user_id FROM users WHERE username=%s", (u,))
            if not cur.fetchone():
                cur.execute("INSERT INTO users (username, password, role) VALUES (%s, %s, %s)",
                            (u, simple_hash(p), r))
        conn.commit()
        print("Users seeded:")
        print("\tadmin: admin123")
        print("\tcoordinator: coord123")
        print("\thospital1: hosp123")
        print("\tdonor1: donor123")

        cur.execute("SELECT user_id FROM users WHERE username='hospital1'")
        hu = cur.fetchone()[0]
        cur.execute("SELECT user_id FROM users WHERE username='donor1'")
        du = cur.fetchone()[0]

        # --- sample hospital ---
        cur.execute("SELECT COUNT(*) FROM hospitals WHERE user_id=%s", (hu,))
        if cur.fetchone()[0] == 0:
            cur.execute(
                "INSERT INTO hospitals (name, city, contact, user_id) VALUES (%s, %s, %s, %s)",
                ("City Hospital", "Metropolis", "011-1234567", hu),
            )

        # --- sample donating body (was wrongly nested inside the hospitals block) ---
        cur.execute("SELECT COUNT(*) FROM donating_bodies WHERE user_id=%s", (du,))
        if cur.fetchone()[0] == 0:
            cur.execute(
                "INSERT INTO donating_bodies (name, type, city, contact, user_id) VALUES (%s, %s, %s, %s, %s)",
                ("Life Savers Org", "NGO", "Metropolis", "011-9876543", du),
            )

        # --- sample inventory (was also wrongly nested) ---
        items = [
            ('O+ Blood Unit',         'Blood',      'O+', 20),
            ('A+ Blood Unit',         'Blood',      'A+', 15),
            ('Below-Knee Prosthetic', 'Prosthetic', None, 8),
            ('Above-Knee Prosthetic', 'Prosthetic', None, 5),
        ]
        for name, cat, bg, qty in items:
            cur.execute("SELECT COUNT(*) FROM inventory WHERE item_name=%s", (name,))
            if cur.fetchone()[0] == 0:
                cur.execute(
                    "INSERT INTO inventory (item_name, category, blood_group, quantity) VALUES (%s, %s, %s, %s)",
                    (name, cat, bg, qty),
                )
        conn.commit()
        print("Sample hospital, donating body, and inventory inserted")
        print("Setup Complete.")

    except Error as e:
        print(f"Error: {e}")
    finally:
        if cur is not None:
            try: cur.close()
            except Exception: pass
        if conn is not None and conn.is_connected():
            conn.close()

if __name__ == "__main__":
    main()