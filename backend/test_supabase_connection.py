"""Test Supabase connection"""
import asyncio
import sys
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text

async def test_connection():
    # Try with pooler (IPv4 friendly)
    # Format: postgresql://postgres.[PROJECT_REF]:[PASSWORD]@aws-0-ap-southeast-1.pooler.supabase.com:6543/postgres
    
    # Or direct connection with IPv6
    DATABASE_URL = "postgresql+asyncpg://postgres:JunaidMomin%402026@db.cozirlaxviuzqjgttvjs.supabase.co:5432/postgres"
    
    print(f"🔗 Testing connection to: {DATABASE_URL.replace('JunaidMomin%402026', '***')}")
    
    try:
        engine = create_async_engine(
            DATABASE_URL,
            echo=False,
            connect_args={
                "ssl": "require",
                "server_settings": {
                    "application_name": "civiclens_test"
                }
            }
        )
        
        async with engine.connect() as conn:
            result = await conn.execute(text("SELECT version();"))
            version = result.scalar()
            print(f"✅ Connection successful!")
            print(f"📦 PostgreSQL version: {version}")
            
            # Check if issues table exists
            result = await conn.execute(text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'issues'
                );
            """))
            table_exists = result.scalar()
            print(f"📊 Issues table exists: {table_exists}")
            
        await engine.dispose()
        return True
        
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    success = asyncio.run(test_connection())
    sys.exit(0 if success else 1)
