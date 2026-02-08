
import sqlite3

def check_sqlite(db_path):
    print(f"Checking {db_path}...")
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT count(*) FROM users")
        user_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT count(*) FROM wards")
        ward_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT count(*) FROM issues")
        issue_count = cursor.fetchone()[0]
        
        print(f"User count: {user_count}")
        print(f"Ward count: {ward_count}")
        print(f"Issue count: {issue_count}")
        
        if user_count > 0:
            print(f"{db_path} is SEEDED.")
        else:
            print(f"{db_path} is EMPTY.")
        conn.close()
    except Exception as e:
        print(f"Error checking {db_path}: {e}")

if __name__ == "__main__":
    check_sqlite("civiclens.db")
    check_sqlite("civiclens_fallback.db")
