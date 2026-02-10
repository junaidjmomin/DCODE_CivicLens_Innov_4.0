import sqlite3

conn = sqlite3.connect('civiclens.db')
cursor = conn.cursor()

print("=== ISSUES ===")
cursor.execute('SELECT tracking_id, reporter_id, status FROM issues LIMIT 15')
for r in cursor.fetchall():
    print(f"  {r}")

print("\n=== SURVEYORS ===")
cursor.execute("SELECT id, email, role FROM users WHERE role IN ('surveyor', 'SURVEYOR')")
for r in cursor.fetchall():
    print(f"  {r}")

print("\n=== ALL USERS ===")
cursor.execute("SELECT id, email, role FROM users LIMIT 10")
for r in cursor.fetchall():
    print(f"  {r}")

conn.close()
