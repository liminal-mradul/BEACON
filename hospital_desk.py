from db import execute_query
from utils import log_action, export_to_csv, safe_int

recent_requests_stack = []

def push_recent(rid):
    recent_requests_stack.append(rid)
    if len(recent_requests_stack) > 10:
        recent_requests_stack.pop(0)

def pop_recent():
    if recent_requests_stack:
        return recent_requests_stack.pop()
    else:
        return None

def list_hospitals():
    rows = execute_query("SELECT hospital_id, name FROM hospitals", fetch=True)
    for h in rows or []:
        print(f"{h['hospital_id']}. {h['name']}")


def list_inventory():
    rows = execute_query(
        "SELECT item_id, item_name, category, blood_group, quantity FROM inventory",
        fetch=True
    )
    for i in rows or []:
        bg = f" [{i['blood_group']}]" if i['blood_group'] else ""
        print(f"{i['item_id']}. {i['item_name']}{bg} ({i['category']}) — Qty {i['quantity']}")

def place_request(uid):
    print("\n--- Place Request ---")
    list_hospitals()
    hid = safe_int("Hospital ID: ")
    list_inventory()
    iid = safe_int("Item ID: ")
    qty = safe_int("Quantity: ", 1)
    print("Tier: 1=Critical (2h), 2=Urgent (6h), 3=Routine (24h)")
    t = safe_int("Tier: ", 1, 3)
    tier = {1: 'Critical', 2: 'Urgent', 3: 'Routine'}[t]

    new_id = execute_query(
        "INSERT INTO requests (hospital_id, item_id, quantity, tier) "
        "VALUES (%s,%s,%s,%s)",
        (hid, iid, qty, tier)
    )
    log_action(uid, f"Placed request #{new_id} (tier={tier})")
    print(f"Request placed. ID = {new_id}")

def view_priority_line(uid):
    print("\n--- Priority Line ---")
    rows = execute_query(
        "SELECT r.request_id, h.name AS hospital, i.item_name, r.quantity, r.tier, "
        "TIMESTAMPDIFF(HOUR, r.request_time, NOW()) AS elapsed, "
        "CASE r.tier WHEN 'Critical' THEN 2 WHEN 'Urgent' THEN 6 ELSE 24 END AS window "
        "FROM requests r "
        "JOIN hospitals h ON r.hospital_id=h.hospital_id "
        "JOIN inventory i ON r.item_id=i.item_id "
        "WHERE r.status='Pending' "
        "ORDER BY FIELD(r.tier,'Critical','Urgent','Routine'), "
        "TIMESTAMPADD(HOUR, "
        "  CASE r.tier WHEN 'Critical' THEN 2 WHEN 'Urgent' THEN 6 ELSE 24 END, "
        "  r.request_time), "
        "r.request_id",
        fetch=True
    )
    if not rows:
        print("No pending requests.")
        return
    print(f"{'ID':<5}{'Hospital':<22}{'Item':<20}{'Qty':<5}{'Tier':<10}"
          f"{'Elapsed':<9}{'Window':<8}{'Flag'}")
    for r in rows:
        e, w = r['elapsed'] or 0, r['window']
        flag = "OVERDUE" if e >= w else ("AT RISK" if e >= w * 0.8 else "OK")
        print(f"{r['request_id']:<5}{r['hospital']:<22}{r['item_name']:<20}"
              f"{r['quantity']:<5}{r['tier']:<10}{e:<9}{w:<8}{flag}")
        push_recent(r['request_id'])

def fulfil_request(uid):
    print("\n--- Fulfil Request ---")
    rid = safe_int("Request ID: ")
    req = execute_query(
        "SELECT * FROM requests WHERE request_id=%s AND status='Pending'",
        (rid,), fetch=True
    )
    if not req:
        print("Not found or already processed.")
        return
    req = req[0]

    stock_rows = execute_query(
        "SELECT quantity FROM inventory WHERE item_id=%s",
        (req['item_id'],), fetch=True
    )
    if not stock_rows:
        print("Item not found in inventory.")
        return
    stock = stock_rows[0]['quantity']

    if stock < req['quantity']:
        print(f"Insufficient stock ({stock} < {req['quantity']}).")
        return

    execute_query("UPDATE inventory SET quantity=quantity-%s WHERE item_id=%s",
                  (req['quantity'], req['item_id']))
    execute_query("UPDATE requests SET status='Fulfilled' WHERE request_id=%s", (rid,))
    log_action(uid, f"Fulfilled request #{rid}")
    print("Fulfilled.")


def show_stack(uid):
    print("\n--- Recently Viewed (Stack demo) ---")
    if not recent_requests_stack:
        print("Stack is empty.")
        return
    print(f"Stack (bottom -> top): {recent_requests_stack}")
    print(f"Popped: {pop_recent()}")


def export_history(uid):
    rows = execute_query(
        "SELECT r.request_id, h.name AS hospital, i.item_name, r.quantity, "
        "r.tier, r.status, r.request_time "
        "FROM requests r "
        "JOIN hospitals h ON r.hospital_id=h.hospital_id "
        "JOIN inventory i ON r.item_id=i.item_id "
        "ORDER BY r.request_id",
        fetch=True
    )
    data = [[r['request_id'], r['hospital'], r['item_name'], r['quantity'],
             r['tier'], r['status'], str(r['request_time'])] for r in rows or []]
    export_to_csv(
        "request_history.csv",
        ["id", "hospital", "item", "qty", "tier", "status", "time"],
        data
    )


def hospital_menu(uid):
    while True:
        print("\n===== Hospital Request Desk =====")
        print("1. Place Request")
        print("2. View Priority Line")
        print("3. Fulfil Request")
        print("4. Recently Viewed Stack")
        print("5. Export History to CSV")
        print("6. Back")
        ch = input("Choice: ").strip()
        if   ch == '1': place_request(uid)
        elif ch == '2': view_priority_line(uid)
        elif ch == '3': fulfil_request(uid)
        elif ch == '4': show_stack(uid)
        elif ch == '5': export_history(uid)
        elif ch == '6': break
        else: print("Invalid choice.")