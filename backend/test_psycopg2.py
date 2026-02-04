import psycopg2
import sys

# Supabase connection details
host = "db.cozirlaxviuzqjgttvjs.supabase.co"
port = 6543  # Try pooler port
database = "postgres"
user = "postgres"
password = "JunaidMomin@2026"

print(f"🔗 Attempting connection to {host}:{port}...")
print(f"   Database: {database}")
print(f"   User: {user}")
print()

try:
    # Try to connect using psycopg2 (synchronous)
    conn = psycopg2.connect(
        host=host,
        port=port,
        database=database,
        user=user,
        password=password,
        sslmode='require',
        connect_timeout=10
    )
    
    print("✅ Connection successful!")
    
    # Test query
    cursor = conn.cursor()
    cursor.execute("SELECT version();")
    version = cursor.fetchone()[0]
    print(f"📊 PostgreSQL version: {version[:50]}...")
    
    # List tables
    cursor.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public'
        ORDER BY table_name;
    """)
    tables = cursor.fetchall()
    
    if tables:
        print(f"\n📋 Existing tables ({len(tables)}):")
        for table in tables:
            print(f"   - {table[0]}")
    else:
        print("\n📋 No tables found (database is empty)")
    
    cursor.close()
    conn.close()
    
    print("\n✅ All tests passed! Supabase is accessible.")
    sys.exit(0)
    
except psycopg2.OperationalError as e:
    print(f"❌ Connection failed: {e}")
    print("\nTroubleshooting:")
    print("1. Check if your IP is allowed in Supabase dashboard")
    print("2. Verify password is correct")
    print("3. Try enabling IPv6 on your network")
    sys.exit(1)
except Exception as e:
    print(f"❌ Unexpected error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
