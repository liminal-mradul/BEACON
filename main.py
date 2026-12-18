from db import execute_query
from utils import simple_hash, log_action
from organ_match import organ_menu
from prosthetic import prosthetic_menu
from hospital_desk import hospital_menu
from donation_intake import donation_menu

MAX_ATTEMPTS = 3

# Which menu choices each role can see / use.
# Unknown roles fall through to {'5'} (logout-only) — safe default.
ROLE_MENUS = {
    'admin':       {'1', '2', '3', '4', '5'},
    'coordinator': {'1', '2', '4', '5'},
    'hospital':    {'3', '4', '5'},
    'donor':       {'4', '5'},
}

MENU_LABELS = {
    '1': 'Organ Donor-Recipient Matching',
    '2': 'Prosthetic Fitting & Rehabilitation',
    '3': 'Hospital Request Desk',
    '4': 'Donation Intake Desk',
    '5': 'Logout',
}

def login():
    print("\n" + "=" * 50)
    print("Welcome to the BEACON Login")
    print("=" * 50)
    username = input("Enter username: ").strip()
    password = input("Enter password: ").strip()
    if not username or not password:
        print("Username and password cannot be empty.")
        return None

    hashed = simple_hash(password)
    rows = execute_query(
        "SELECT user_id, role, locked FROM users WHERE username=%s AND password=%s",
        (username, hashed),
        fetch=True,
    )
    if not rows:
        u = execute_query(
            "SELECT user_id, failed_attempts FROM users WHERE username=%s",
            (username,), fetch=True,
        )
        if u:
            attempts = u[0]['failed_attempts'] + 1
            lock = attempts >= MAX_ATTEMPTS
            execute_query(
                "UPDATE users SET failed_attempts=%s, locked=%s WHERE user_id=%s",
                (attempts, lock, u[0]['user_id']),
            )
            if lock:
                print("Account locked due to too many failed attempts.")
                return None
        print("Invalid credentials.")
        return None

    user = rows[0]
    if user['locked']:
        print("Account is locked. Please contact admin.")
        return None

    execute_query(
        "UPDATE users SET failed_attempts=0 WHERE user_id=%s",
        (user['user_id'],),
    )
    log_action(user['user_id'], "Login successful")
    print(f"\nWelcome, {username}  (role: {user['role']})")
    return user

def main_menu(user):
    uid = user['user_id']
    role = user['role']
    allowed = ROLE_MENUS.get(role, {'5'})   # unknown role -> logout only

    while True:
        print("\n" + "-" * 50)
        print(f"  MAIN MENU    (user_id={uid}, role={role})")
        print("-" * 50)
        for key in sorted(allowed, key=int):
            print(f"{key}. {MENU_LABELS[key]}")

        ch = input("Choice: ").strip()

        if ch not in MENU_LABELS:
            print("Invalid choice.")
            continue
        if ch not in allowed:
            print(f"Access denied: '{MENU_LABELS[ch]}' is not available for role '{role}'.")
            continue

        try:
            if ch == '1':
                organ_menu(uid)
            elif ch == '2':
                prosthetic_menu(uid)
            elif ch == '3':
                hospital_menu(uid)
            elif ch == '4':
                donation_menu(uid, role)   # pass role for sub-menu gating
            elif ch == '5':
                log_action(uid, "Logout")
                print("Logged out.")
                break
        except Exception as e:
            print(f"[ERROR] {e}")

if __name__ == "__main__":
    user = login()
    if user:
        main_menu(user)