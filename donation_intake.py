#   - BLOOD: must have a referring hospital, submitted by a donating body
#   - ORGAN: must be submitted by an institution OR a hospital, and needs a referring/verifying hospital

from db import execute_query
from utils import safe_int, log_action

def _list_hospitals():
    rows = execute_query("SELECT hospital_id, name FROM hospitals", fetch=True)
    for h in rows or []:
        print(f"  {h['hospital_id']}. {h['name']}")

def _list_bodies():
    rows = execute_query("SELECT body_id, name, type FROM donating_bodies", fetch=True)
    for b in rows or []:
        print(f"  {b['body_id']}. {b['name']}  ({b['type']})")

def submit_application(uid):
    print("\n--- Submit Donation Application ---")
    print("Type: 1 = Blood, 2 = Organ, 3 = Prosthetic")
    t = safe_int("Choice: ", 1, 3)
    dtype = {1: 'Blood', 2: 'Organ', 3: 'Prosthetic'}[t]

    body_id = None
    submitting_hid = None
    referring_hid = None

    # BLOOD: body submits; must have referring hospital
    if dtype == 'Blood':
        print("\nBlood donation must be referred by a hospital.")
        _list_hospitals()
        referring_hid = safe_int("Referring hospital ID: ")
        if not execute_query("SELECT hospital_id FROM hospitals WHERE hospital_id=%s",
                             (referring_hid,), fetch=True):
            print("Hospital not found.")
            return
        print("\nSubmitting institution (donating body):")
        _list_bodies()
        body_id = safe_int("Body ID: ")
        if not execute_query("SELECT body_id FROM donating_bodies WHERE body_id=%s",
                             (body_id,), fetch=True):
            print("Body not found.")
            return

    # ORGAN: institution OR hospital submits; needs referral
    elif dtype == 'Organ':
        print("\nOrgan donation must come from an institution or a hospital.")
        print("Submitted by: 1 = Institution, 2 = Hospital")
        src = safe_int("Choice: ", 1, 2)
        if src == 1:
            _list_bodies()
            body_id = safe_int("Body ID: ")
            if not execute_query("SELECT body_id FROM donating_bodies WHERE body_id=%s",
                                 (body_id,), fetch=True):
                print("Body not found.")
                return
        else:
            _list_hospitals()
            submitting_hid = safe_int("Hospital ID: ")
            if not execute_query("SELECT hospital_id FROM hospitals WHERE hospital_id=%s",
                                 (submitting_hid,), fetch=True):
                print("Hospital not found.")
                return

        print("\nReferring / verifying hospital:")
        _list_hospitals()
        referring_hid = safe_int("Referring hospital ID: ")
        if not execute_query("SELECT hospital_id FROM hospitals WHERE hospital_id=%s",
                             (referring_hid,), fetch=True):
            print("Hospital not found.")
            return

    # PROSTHETIC: institution submits 
    else:
        _list_bodies()
        body_id = safe_int("Submitting body ID: ")
        if not execute_query("SELECT body_id FROM donating_bodies WHERE body_id=%s",
                             (body_id,), fetch=True):
            print("Body not found.")
            return

    details = input("Details: ").strip()
    urg = safe_int("Urgency (1-10): ", 1, 10)

    new_id = execute_query(
        "INSERT INTO donation_applications "
        "(body_id, submitting_hospital_id, referring_hospital_id, "
        " donation_type, details, urgency_score) "
        "VALUES (%s,%s,%s,%s,%s,%s)",
        (body_id, submitting_hid, referring_hid, dtype, details, urg)
    )
    log_action(uid, f"Submitted {dtype} donation application #{new_id}")
    print(f"Application submitted. ID = {new_id}")

def view_applications(uid):
    print("\n--- All Donation Applications ---")
    rows = execute_query(
        "SELECT a.application_id, b.name AS submitter, a.donation_type, a.details, a.urgency_score, a.status "
        "FROM donation_applications a, donating_bodies b "
        "WHERE a.body_id = b.body_id "
        "UNION "
        "SELECT a.application_id, h.name AS submitter, a.donation_type, a.details, a.urgency_score, a.status "
        "FROM donation_applications a, hospitals h "
        "WHERE a.submitting_hospital_id = h.hospital_id "
        "ORDER BY status DESC, urgency_score DESC",
        fetch=True
    )
    if not rows:
        print("None.")
        return
    print(f"{'ID':<5}{'Submitter':<22}{'Type':<10}{'Urg':<5}{'Status':<10}{'Details'}")
    for r in rows:
        print(f"{r['application_id']:<5}{(r['submitter'] or '-'):<22}"
              f"{r['donation_type']:<10}{r['urgency_score']:<5}"
              f"{r['status']:<10}{(r['details'] or '')[:30]}")

def approve_application(uid):
    aid = safe_int("Application ID to approve: ")
    a = execute_query(
        "SELECT * FROM donation_applications "
        "WHERE application_id=%s AND status='Pending'",
        (aid,), fetch=True
    )
    if not a:
        print("Not pending.")
        return
    a = a[0]

    if a['donation_type'] == 'Blood':
        bg  = input("Blood group for these units: ").strip().upper()
        qty = safe_int("Units to add: ", 1)
        item_name = f"{bg} Blood Unit"
        existing = execute_query(
            "SELECT item_id FROM inventory WHERE item_name=%s",
            (item_name,), fetch=True
        )
        if existing:
            execute_query(
                "UPDATE inventory SET quantity = quantity + %s WHERE item_id=%s",
                (qty, existing[0]['item_id'])
            )
        else:
            execute_query(
                "INSERT INTO inventory (item_name, category, blood_group, quantity) "
                "VALUES (%s,'Blood',%s,%s)",
                (item_name, bg, qty)
            )
        print(f"Inventory updated: +{qty} {bg} units")

    
    elif a['donation_type'] == 'Organ':
        name    = input("Donor name: ").strip()
        age     = safe_int("Age: ", 18, 100)
        bg      = input("Blood group: ").strip().upper()
        organ   = input("Organ: ").strip().title()
        city    = input("City: ").strip()
        contact = input("Contact: ").strip()

        if a['body_id'] is not None:
            source_type, source_hid, source_bid = 'Institution', None, a['body_id']
        else:
            source_type, source_hid, source_bid = 'Hospital', a['submitting_hospital_id'], None

        execute_query(
            "INSERT INTO donors "
            "(name, age, blood_group, organ, city, contact, "
            " source_type, source_hospital_id, source_body_id) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (name, age, bg, organ, city, contact,
             source_type, source_hid, source_bid)
        )
        print("Donor row created; available for matching.")

    execute_query(
        "UPDATE donation_applications SET status='Approved' WHERE application_id=%s",
        (aid,)
    )
    log_action(uid, f"Approved application #{aid} ({a['donation_type']})")
    print("Approved.")


def purge_application(uid):
    aid = safe_int("Application ID to purge: ")
    a = execute_query(
        "SELECT * FROM donation_applications "
        "WHERE application_id=%s AND status='Pending'",
        (aid,), fetch=True
    )
    if not a:
        print("Not pending.")
        return
    execute_query(
        "UPDATE donation_applications SET status='Purged' WHERE application_id=%s",
        (aid,)
    )
    log_action(uid, f"Purged donation application #{aid}")
    print("Purged.")


def move_to_next(uid):
    aid = safe_int("Application ID: ")
    a = execute_query(
        "SELECT urgency_score FROM donation_applications "
        "WHERE application_id=%s AND status='Pending'",
        (aid,), fetch=True
    )
    if not a:
        print("Not pending.")
        return
    new_urg = min(10, a[0]['urgency_score'] + 2)
    execute_query(
        "UPDATE donation_applications SET urgency_score=%s, status='Moved' "
        "WHERE application_id=%s",
        (new_urg, aid)
    )
    log_action(uid, f"Moved application #{aid} to urgency {new_urg}")
    print(f"Moved. New urgency = {new_urg}")

def donation_menu(uid, role='donor'):
    """Mixed-role desk.

    Everyone with access (donor, hospital, coordinator, admin) can submit
    and view applications. Only coordinators and admins can approve, purge,
    or reprioritise them.
    """
    can_review = role in ('admin', 'coordinator')

    while True:
        print("\n===== Donation Intake Desk =====")
        print("1. Submit Application")
        print("2. View All Applications")
        if can_review:
            print("3. Approve Application")
            print("4. Purge Application")
            print("5. Move to Next Priority")
        print("6. Back")

        ch = input("Choice: ").strip()

        if ch == '1':
            submit_application(uid)
        elif ch == '2':
            view_applications(uid)
        elif ch == '3':
            if can_review:
                approve_application(uid)
            else:
                print("Access denied: only coordinators/admins can approve.")
        elif ch == '4':
            if can_review:
                purge_application(uid)
            else:
                print("Access denied: only coordinators/admins can purge.")
        elif ch == '5':
            if can_review:
                move_to_next(uid)
            else:
                print("Access denied: only coordinators/admins can reprioritise.")
        elif ch == '6':
            break
        else:
            print("Invalid choice.")