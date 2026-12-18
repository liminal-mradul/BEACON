from db import execute_query


if __name__ == "__main__":
    print("Type a SQL query and press Enter. Empty line to exit.")
    print("Examples:")
    print("  SELECT * FROM users;")
    print("  SELECT * FROM donors;")
    print("  SELECT tier, COUNT(*) FROM requests GROUP BY tier;")
    while True:
        q = input("\nSQL> ").strip()
        if not q:
            break
        try:
            rows = execute_query(q, fetch=True)
            if rows is None:
                print("(query failed — see error above)")
            elif len(rows) == 0:
                print("(0 rows)")
            else:
                for r in rows:
                    print(r)
        except Exception as e:
            print(f"[ERROR] {e}")