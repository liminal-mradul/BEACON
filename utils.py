import csv
from db import execute_query
 
BLOOD_GROUPS = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']
TIER_RANK = {
    'Critical': 1,
    'Urgent': 2,
    'Routine': 3
    }
TIER_WINDOW = {
    'Critical': 24,  # hours
    'Urgent': 72,    # hours
    'Routine': 168   # hours (7 days)
}

def validate_blood_group(bg):
    return bg.strip().upper() in BLOOD_GROUPS

def simple_hash(pw, salt="beacon"):
    #Hashing password with string manipulation used two mersenne primes
    text = salt + pw + pw[::-1]
    total = 8191
    for i, ch in enumerate(text, start=1):
        total = (total * 31) + (ord(ch) * i)
        total = total % 1000000007  
    
    chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  
    hash_code = ""
    
    for _ in range(8):
        index = total % len(chars)   
        hash_code += chars[index]    
        total = total // 7 + 13     
        
    return hash_code

def log_action(user_id, action):
    execute_query(
        "INSERT INTO audit_log (user_id, action) VALUES (%s, %s)", (user_id, action)
    )

def export_to_csv(filename, headers, rows):
    with open(filename, 'w', newline='',) as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)
    print(f"CSV Exported: {filename}")

def write_text_report(filename, content):
    with open(filename, 'w') as f:
        f.write(content)
    print(f"[TEXT] Report -> {filename}")

def safe_int(prompt, min_val=None, max_val=None):
    while True:
        try:
            v = int(input(prompt))
            if (min_val is not None and v < min_val) or (max_val is not None and v > max_val):
                print(f"Please enter a number between {min_val} and {max_val}.")
                continue
            return v
        except ValueError:
            print("Please enter a valid integer.")

def safe_float(prompt):
    while True:
        try:
            return float(input(prompt))
        except ValueError:
            print("  Enter a valid number.")
