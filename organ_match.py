from db import execute_query
from utils import (validate_blood_group, log_action, export_to_csv, safe_int)

# donor blood group: list of recipient blood groups it can donate to

COMPATIBILITY = {
    'O-': ['O-', 'O+', 'A-', 'A+', 'B-', 'B+', 'AB-', 'AB+'],
    'O+': ['O+', 'A+', 'B+', 'AB+'],
    'A-': ['A-', 'A+', 'AB-', 'AB+'],
    'A+': ['A+', 'AB+'],
    'B-': ['B-', 'B+', 'AB-', 'AB+'],
    'B+': ['B+', 'AB+'],
    'AB-': ['AB-', 'AB+'],
    'AB+': ['AB+']
}

def compatible_donor_groups(recipient_bg):
    return [d for d, recs in COMPATIBILITY.items() if recipient_bg in recs]

def _list_hospitals():
    rows = execute_query("SELECT hospital_id, name, city FROM hospitals", fetch=True)
    for h in rows or []:
        print(f"  {h['hospital_id']}. {h['name']} ({h['city']})")

def _list_bodies():
    rows = execute_query("SELECT body_id, name, type FROM donating_bodies", fetch=True)
    for b in rows or []:
        print(f"  {b['body_id']}. {b['name']} ({b['type']})")


def register_donor(uid):
    print("\n--- Register Donor (Organ) ---")
    print("Organ donors must be registered THROUGH a Hospital or an Institution.")
    print("Source: 1 = Hospital, 2 = Institution")
    src = safe_int("Choice: ", 1, 2)
    if src == 1:
        _list_hospitals()
        hid = safe_int("Hospital ID: ")
        if not execute_query("SELECT hospital_id FROM hospitals WHERE hospital_id=%s", (hid,), fetch=True):
            print("Hospital not found.")
            return
        source_type, source_hid, source_bid = 'Hospital', hid, None
    else:
        _list_bodies()
        bid = safe_int("Body ID: ")
        if not execute_query("SELECT body_id FROM donating_bodies WHERE body_id=%s", (bid,), fetch=True):
            print("Donating body not found.")
            return
        source_type, source_hid, source_bid = 'Institution', None, bid

    name =  input("Donor Name: ").strip()
    if not name:
        print("Name required.")
        return
    age = safe_int("Age: ", 0, 120)
    bg = input("Blood Group (O-, O+, A-, A+, B-, B+, AB-, AB+): ").strip().upper()
    if not validate_blood_group(bg):
        print("Invalid blood group.")
        return
    organ = input("Organ: ").strip()
    city = input("City: ").strip()
    contact = input("Contact Info: ").strip()

    new_id = execute_query(
        "INSERT INTO donors "
        "(name, age, blood_group, organ, city, contact, "
        " source_type, source_hospital_id, source_body_id) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (name, age, bg, organ, city, contact,
         source_type, source_hid, source_bid)
    )
    log_action(uid, f"Registered organ donor #{new_id} via {source_type}")
    print(f"Donor registered. ID = {new_id}  (source: {source_type})")

def register_recipient(uid):
    print("\n--- Register Recipient ---")
    name =  input("Recipient Name: ").strip()
    if not name:
        print("Name required.")
        return
    age = safe_int("Age: ", 0, 120)
    bg = input("Blood Group (O-, O+, A-, A+, B-, B+, AB-, AB+): ").strip().upper()
    if not validate_blood_group(bg):
        print("Invalid blood group.")
        return
    organ = input("Organ Needed: ").strip()
    urgency = safe_int("Urgency (1-10): ", 1, 10)
    since   = input("Waiting since (YYYY-MM-DD): ").strip()
    city = input("City: ").strip()
    contact = input("Contact Info: ").strip()

    new_id = execute_query(
        "INSERT INTO recipients "
        "(name, age, blood_group, organ, urgency_score, waiting_since, city, contact) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
        (name, age, bg, organ, urgency, since, city, contact)
    )
    log_action(uid, f"Registered recipient #{new_id}")
    print(f"Recipient registered. ID = {new_id}")

def find_matches(uid):
    print("\n--- Find Matches ---")
    organ = input("Organ: ").strip().title()
    bg = input("Recipient Blood Group (O-, O+, A-, A+, B-, B+, AB-, AB+): ").strip().upper()
    if not validate_blood_group(bg):
        print("Invalid blood group.")
        return
    
    groups = compatible_donor_groups(bg)
    ph = ','.join(['%s'] * len(groups))
    donors = execute_query(
        f"SELECT donor_id, name, blood_group, city, contact, source_type "
        f"FROM donors "
        f"WHERE available=TRUE AND organ=%s AND blood_group IN ({ph}) "
        f"ORDER BY blood_group",
        [organ] + groups, fetch=True
    )

    print(f"\nCompatible donors for {organ} (recipient {bg}):")
    if not donors:
        print("  No compatible donors found.")
    else:
        print(f"{'ID':<5}{'Name':<20}{'BG':<6}{'City':<15}{'Source':<12}{'Contact'}")
        for d in donors:
            print(f"{d['donor_id']:<5}{d['name']:<20}{d['blood_group']:<6}"
                  f"{(d['city'] or ''):<15}{d['source_type']:<12}{(d['contact'] or '')}")
    
    recips = execute_query(
        "SELECT recipient_id, name, urgency_score, waiting_since "
        "FROM recipients "
        "WHERE status='Waiting' AND organ=%s AND blood_group=%s "
        "ORDER BY urgency_score DESC, waiting_since ASC",
        (organ, bg), fetch=True
    )
    print(f"\nWaiting recipients for {organ} ({bg}):")
    if not recips:
        print("  None waiting.")
    else:
        for r in recips:
            print(f"  #{r['recipient_id']}  {r['name']:<20} "
                  f"urgency {r['urgency_score']}  since {r['waiting_since']}")


def confirm_match(uid):
    print("\n--- Confirm Match ---")
    donor_id = safe_int("Donor ID: ")
    rec_id   = safe_int("Recipient ID: ")
    
    d = execute_query("SELECT * FROM donors WHERE donor_id=%s AND available=TRUE",
                      (donor_id,), fetch=True)
    r = execute_query("SELECT * FROM recipients WHERE recipient_id=%s AND status='Waiting'",
                      (rec_id,), fetch=True)
    if not d:
        print("Donor not available.")
        return
    if not r:
        print("Recipient not waiting.")
        return
    
    match_id = execute_query(
        "INSERT INTO matches (donor_id, recipient_id) VALUES (%s,%s)",
        (donor_id, rec_id)
    )
    execute_query("UPDATE donors SET available=FALSE WHERE donor_id=%s", (donor_id,))
    execute_query("UPDATE recipients SET status='Matched' WHERE recipient_id=%s", (rec_id,))
    log_action(uid, f"Match #{match_id}: donor {donor_id} -> recipient {rec_id}")
    print(f"Match confirmed. Match ID = {match_id}")

def reverse_match(uid):
    print("\n--- Reverse Match ---")
    mid = safe_int("Match ID: ")
    m = execute_query("SELECT * FROM matches WHERE match_id=%s AND status='Active'",
                      (mid,), fetch=True)
    if not m:
        print("Active match not found.")
        return
    m = m[0]
    execute_query("UPDATE donors SET available=TRUE WHERE donor_id=%s", (m['donor_id'],))
    execute_query("UPDATE recipients SET status='Waiting' WHERE recipient_id=%s", (m['recipient_id'],))
    execute_query("UPDATE matches SET status='Reversed' WHERE match_id=%s", (mid,))
    log_action(uid, f"Reversed match #{mid}")
    print("Reversed.")

def ageing_report(uid):
    print("\n--- Ageing Report (>90 days) ---")
    rows = execute_query(
        "SELECT name, organ, urgency_score, waiting_since, "
        "DATEDIFF(CURDATE(), waiting_since) AS days "
        "FROM recipients WHERE status='Waiting' "
        "AND DATEDIFF(CURDATE(), waiting_since) > 90 "
        "ORDER BY days DESC",
        fetch=True
    )
    if not rows:
        print("No recipients waiting > 90 days.")
        return
    print(f"{'Name':<20}{'Organ':<12}{'Urg':<5}{'Since':<12}{'Days'}")
    for r in rows:
        print(f"{r['name']:<20}{r['organ']:<12}{r['urgency_score']:<5}"
              f"{str(r['waiting_since']):<12}{r['days']}")

def stats_report(uid):
    print("\n--- Statistics ---")

    print("Donors per blood group:")
    rows = execute_query(
        "SELECT blood_group, COUNT(*) AS n FROM donors "
        "GROUP BY blood_group ORDER BY blood_group",
        fetch=True
    )
    for r in rows or []:
        print(f"  {r['blood_group']:<5} {r['n']:>3}  {'#' * r['n']}")

    print("\nMost in-demand organs (Waiting):")
    rows = execute_query(
        "SELECT organ, COUNT(*) AS n FROM recipients "
        "WHERE status='Waiting' GROUP BY organ ORDER BY n DESC",
        fetch=True
    )
    for r in rows or []:
        print(f"  {r['organ']:<15} {r['n']}")

def export_donors(uid):
    rows = execute_query(
        "SELECT donor_id, name, age, blood_group, organ, city, contact, "
        "source_type, available FROM donors ORDER BY donor_id",
        fetch=True
    )
    data = [[r['donor_id'], r['name'], r['age'], r['blood_group'],
             r['organ'], r['city'], r['contact'], r['source_type'], r['available']]
            for r in rows or []]
    export_to_csv(
        "donors_export.csv",
        ["donor_id", "name", "age", "blood_group", "organ",
         "city", "contact", "source_type", "available"],
        data
    )

def organ_menu(uid):
    while True:
        print("\n===== Organ Donor-Recipient Matching =====")
        print("1. Register Donor (via Hospital/Institution)")
        print("2. Register Recipient")
        print("3. Find Matches")
        print("4. Confirm Match")
        print("5. Reverse Match")
        print("6. Ageing Report")
        print("7. Statistics")
        print("8. Export Donors to CSV")
        print("9. Back")
        ch = input("Choice: ").strip()
        if   ch == '1': register_donor(uid)
        elif ch == '2': register_recipient(uid)
        elif ch == '3': find_matches(uid)
        elif ch == '4': confirm_match(uid)
        elif ch == '5': reverse_match(uid)
        elif ch == '6': ageing_report(uid)
        elif ch == '7': stats_report(uid)
        elif ch == '8': export_donors(uid)
        elif ch == '9': break
        else: print("Invalid choice.")
