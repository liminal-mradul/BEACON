from db import execute_query
from utils import log_action, write_text_report, safe_int, safe_float

def register_patient(uid):
    print("\n--- Register Patient ---")
    name = input("Name: ").strip()
    if not name:
        print("Name required.")
        return
    amp  = input("Amputation type: ").strip()
    side = input("Limb side (Left/Right/Both): ").strip().title()
    if side not in ('Left', 'Right', 'Both'):
        print("Invalid side.")
        return
    contact = input("Contact: ").strip()

    new_id = execute_query(
        "INSERT INTO patients (name, amputation_type, limb_side, contact) "
        "VALUES (%s,%s,%s,%s)",
        (name, amp, side, contact)
    )
    log_action(uid, f"Registered patient #{new_id}")
    print(f"Patient registered. ID = {new_id}")

def add_prosthetic(uid):
    print("\n--- Add Prosthetic ---")
    pid = safe_int("Patient ID: ")
    if not execute_query("SELECT patient_id FROM patients WHERE patient_id=%s",
                         (pid,), fetch=True):
        print("Patient not found.")
        return
    ptype    = input("Type (below-knee/above-knee/upper-limb): ").strip()
    material = input("Material: ").strip()
    fdate    = input("Fitting date (YYYY-MM-DD): ").strip()
    cost     = safe_float("Cost: ")
    status   = input("Status (Ordered/Measured/Fitted/In-Repair): ").strip().title()
    if status not in ('Ordered', 'Measured', 'Fitted', 'In-Repair'):
        print("Invalid status.")
        return

    new_id = execute_query(
        "INSERT INTO prosthetics (patient_id, type, material, fitting_date, cost, status) "
        "VALUES (%s,%s,%s,%s,%s,%s)",
        (pid, ptype, material, fdate, cost, status)
    )
    log_action(uid, f"Added prosthetic #{new_id} for patient {pid}")
    print(f"Prosthetic added. ID = {new_id}")

def log_session(uid):
    print("\n--- Log Rehabilitation Session ---")
    pid       = safe_int("Patient ID: ")
    score     = safe_int("Mobility score (1-10): ", 1, 10)
    therapist = input("Therapist: ").strip()
    remarks   = input("Remarks: ").strip()

    execute_query(
        "INSERT INTO rehab_sessions "
        "(patient_id, session_date, mobility_score, therapist, remarks) "
        "VALUES (%s, CURDATE(), %s, %s, %s)",
        (pid, score, therapist, remarks)
    )
    log_action(uid, f"Rehab session for patient {pid} (score={score})")
    print("Session logged.")

def view_progress(uid):
    print("\n--- Patient Progress ---")
    pid = safe_int("Patient ID: ")
    p = execute_query("SELECT * FROM patients WHERE patient_id=%s", (pid,), fetch=True)
    if not p:
        print("Not found.")
        return
    p = p[0]
    print(f"\nPatient: {p['name']}  |  Amputation: {p['amputation_type']}  |  Side: {p['limb_side']}")
    sessions = execute_query(
        "SELECT session_date, mobility_score, therapist FROM rehab_sessions "
        "WHERE patient_id=%s ORDER BY session_date",
        (pid,), fetch=True
    )
    if not sessions:
        print("No sessions recorded.")
        return
    for s in sessions:
        bar = '#' * s['mobility_score'] + '-' * (10 - s['mobility_score'])
        print(f"  {s['session_date']}  [{bar}] {s['mobility_score']}/10  ({s['therapist']})")

    if input("\nExport to text file? (y/n): ").strip().lower() == 'y':
        text = (f"Patient: {p['name']}\n"
                f"Amputation: {p['amputation_type']}\n"
                f"Side: {p['limb_side']}\n\n")
        for s in sessions:
            text += f"{s['session_date']}: {s['mobility_score']}/10 - {s['therapist']}\n"
        write_text_report(f"patient_{pid}_progress.txt", text)

def overdue_followup(uid):
    print("\n--- Overdue Follow-up (>30 days) ---")
    rows = execute_query(
        "SELECT p.patient_id, p.name, MAX(r.session_date) AS last_session, "
        "DATEDIFF(CURDATE(), MAX(r.session_date)) AS days_since "
        "FROM patients p LEFT JOIN rehab_sessions r ON p.patient_id=r.patient_id "
        "GROUP BY p.patient_id, p.name "
        "HAVING last_session IS NULL OR DATEDIFF(CURDATE(), last_session) > 30",
        fetch=True
    )
    if not rows:
        print("No overdue patients.")
        return
    for r in rows:
        last = r['last_session'] or "Never"
        days = r['days_since'] if r['days_since'] is not None else "-"
        print(f"  #{r['patient_id']}  {r['name']:<20} last={last}  days={days}")

def prosthetic_menu(uid):
    while True:
        print("\n===== Prosthetic Fitting & Rehabilitation =====")
        print("1. Register Patient")
        print("2. Add Prosthetic")
        print("3. Log Rehabilitation Session")
        print("4. View Patient Progress")
        print("5. Overdue Follow-up Report")
        print("6. Back")
        ch = input("Choice: ").strip()
        if   ch == '1': register_patient(uid)
        elif ch == '2': add_prosthetic(uid)
        elif ch == '3': log_session(uid)
        elif ch == '4': view_progress(uid)
        elif ch == '5': overdue_followup(uid)
        elif ch == '6': break
        else: print("Invalid choice.")
