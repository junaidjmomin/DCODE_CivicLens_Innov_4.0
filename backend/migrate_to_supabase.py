import asyncio
import os
import sys
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import select, inspect

# Add backend directory to python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.config import settings
from app.core.database import Base
from app.models import *  # Import all models to register them

# Source Database (SQLite)
SQLITE_URL = "sqlite+aiosqlite:///./civiclens_fallback.db"

# Destination Database (PostgreSQL from .env)
# The settings object already loads DATABASE_URL from .env
POSTGRES_URL = settings.async_database_url

async def migrate():
    print("🚀 Starting migration from SQLite to Supabase (PostgreSQL)...")
    print(f"📦 Source (SQLite): {SQLITE_URL}")
    print(f"cloud Destination (PostgreSQL): {POSTGRES_URL}")

    if "sqlite" in POSTGRES_URL:
        print("❌ Error: Destination DATABASE_URL in .env seems to still be SQLite.")
        print("   Please update backend/.env with your Supabase connection string.")
        return

    # Create Engines
    source_engine = create_async_engine(SQLITE_URL, echo=False)
    dest_engine = create_async_engine(POSTGRES_URL, echo=False, connect_args={"ssl": "require"})

    # Create Sessions
    SourceSession = async_sessionmaker(source_engine, expire_on_commit=False)
    DestSession = async_sessionmaker(dest_engine, expire_on_commit=False)

    async with dest_engine.begin() as conn:
        print("✨ Creating tables in Supabase...")
        await conn.run_sync(Base.metadata.create_all)
    
    # Get tables in dependency order
    sorted_tables = Base.metadata.sorted_tables

    async with SourceSession() as source_session, DestSession() as dest_session:
        for table in sorted_tables:
            table_name = table.name
            print(f"🔄 Migrating table: {table_name}...")
            
            # Read data from source
            # We use text() query to be model-agnostic or just raw select
            # Using the ORM model class is better if we can map table name to class
            # But raw insert is generic and easier for migration script
            
            try:
                # Select all rows from source table
                result = await source_session.execute(text(f"SELECT * FROM {table_name}"))
                rows = result.mappings().all()
                
                if not rows:
                    print(f"   ℹ️  Table {table_name} is empty. Skipping.")
                    continue
                
                print(f"   📥 Found {len(rows)} rows. Inserting...")

                # Insert into destination
                # We construct a generic insert statement
                # simple 'INSERT INTO table (col1, col2) VALUES (:col1, :col2)'
                
                if rows:
                    # SQLAlchemy Core Insert
                    await dest_session.execute(
                        table.insert(),
                        rows
                    )
                    await dest_session.commit()
                    print(f"   ✅ Migrated {len(rows)} rows for {table_name}")
                
            except Exception as e:
                print(f"   ❌ Error migrating {table_name}: {e}")
                await dest_session.rollback()

    await source_engine.dispose()
    await dest_engine.dispose()
    print("🎉 Migration completed!")

if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(migrate())
