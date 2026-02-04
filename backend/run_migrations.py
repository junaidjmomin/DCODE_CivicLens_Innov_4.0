"""
Run database migrations

This script applies all pending migrations to the database.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add backend directory to python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.core.config import settings

async def run_migrations():
    """Run all pending migrations."""
    print("🔄 Running database migrations...")
    print(f"📦 Database: {settings.async_database_url}")
    
    # Create engine
    engine = create_async_engine(settings.async_database_url, echo=True)
    SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    
    async with SessionLocal() as db:
        # Import and run migration 004
        try:
            # Import the migration module
            migrations_dir = Path(__file__).parent / 'migrations'
            sys.path.insert(0, str(migrations_dir))
            
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "migration_004",
                migrations_dir / "004_add_department_to_issues.py"
            )
            migration_004 = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(migration_004)
            
            print("\n🚀 Running migration 004: Add department field to issues...")
            await migration_004.upgrade(db)
            print("✅ Migration 004 completed successfully\n")
        except Exception as e:
            print(f"❌ Migration 004 failed: {e}")
            import traceback
            traceback.print_exc()
            await db.rollback()
            raise
    
    await engine.dispose()
    print("✨ All migrations completed!")

if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(run_migrations())
