from sqlalchemy.ext.asyncio import create_async_engine
import asyncio
import sys

# Neon connection details
DATABASE_URL = "postgresql+asyncpg://neondb_owner:npg_MQI8Ozo2lAvW@ep-rough-heart-ai1xpg8u-pooler.c-4.us-east-1.aws.neon.tech/neondb"

print(f"🔗 Testing connection to: {DATABASE_URL.split('@')[1].split('/')[0]}...")
print()

async def test_connection():
    try:
        # Create engine with SSL
        engine = create_async_engine(
            DATABASE_URL,
            echo=False,
            connect_args={
                "ssl": "require",
                "server_settings": {"application_name": "knowcode_test"}
            }
        )
        
        # Test connection
        async with engine.connect() as conn:
            print("✅ Connection successful!")
            
            # Get PostgreSQL version
            result = await conn.execute(
                __import__('sqlalchemy').text("SELECT version();")
            )
            version = (await result.fetchone())[0]
            print(f"📊 PostgreSQL version: {version[:60]}...")
            
            # List existing tables
            result = await conn.execute(
                __import__('sqlalchemy').text("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public'
                    ORDER BY table_name;
                """)
            )
            tables = await result.fetchall()
            
            if tables:
                print(f"\n📋 Existing tables ({len(tables)}):")
                for table in tables:
                    print(f"   - {table[0]}")
            else:
                print("\n📋 No tables found (database is empty - ready for migration)")
        
        await engine.dispose()
        print("\n✅ Neon connection test passed!")
        return True
        
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_connection())
    sys.exit(0 if success else 1)
