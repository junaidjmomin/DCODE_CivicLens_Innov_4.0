#!/usr/bin/env python3
"""
Test Database Connection with Fallback for CivicLens Backend

This script tests PostgreSQL connection and falls back to SQLite if needed.
"""

import asyncio
import sys
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv("backend/.env")

# Add backend to path
sys.path.append(str(Path(__file__).parent / "backend"))

from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text

async def test_postgresql_connection():
    """Test PostgreSQL Neon database connection."""
    print("🔍 Testing PostgreSQL (Neon) Connection")
    print("=" * 40)
    
    # Original Neon URL
    neon_url = "postgresql+asyncpg://neondb_owner:npg_MVL3Cqn5iQPr@ep-young-block-ahwiwizx-pooler.c-3.us-east-1.aws.neon.tech/neondb"
    
    try:
        print(f"📊 Connecting to: {neon_url}")
        
        engine = create_async_engine(
            neon_url,
            echo=False,
            connect_args={
                "ssl": "require",
                "server_settings": {
                    "application_name": "civiclens_test"
                }
            }
        )
        
        async with engine.begin() as conn:
            result = await conn.execute(text("SELECT 1 as test, version() as pg_version"))
            row = result.fetchone()
            print(f"✅ PostgreSQL Connection successful!")
            print(f"   Test query: {row[0]}")
            print(f"   PostgreSQL version: {row[1]}")
            
        await engine.dispose()
        return True, neon_url
        
    except Exception as e:
        print(f"❌ PostgreSQL connection failed: {e}")
        print(f"🔧 Error type: {type(e).__name__}")
        return False, str(e)

async def test_sqlite_fallback():
    """Test SQLite fallback connection."""
    print("\n🔍 Testing SQLite Fallback Connection")
    print("=" * 40)
    
    sqlite_url = "sqlite+aiosqlite:///./civiclens_fallback.db"
    
    try:
        print(f"📊 Connecting to: {sqlite_url}")
        
        engine = create_async_engine(
            sqlite_url,
            echo=False,
            connect_args={"check_same_thread": False}
        )
        
        async with engine.begin() as conn:
            result = await conn.execute(text("SELECT 1 as test, sqlite_version() as sqlite_version"))
            row = result.fetchone()
            print(f"✅ SQLite Connection successful!")
            print(f"   Test query: {row[0]}")
            print(f"   SQLite version: {row[1]}")
            
        await engine.dispose()
        return True, sqlite_url
        
    except Exception as e:
        print(f"❌ SQLite connection failed: {e}")
        return False, str(e)

async def update_env_with_working_db(working_url):
    """Update .env file with working database URL."""
    env_file = Path("backend/.env")
    
    if env_file.exists():
        # Read current content
        with open(env_file, 'r') as f:
            content = f.read()
        
        # Update DATABASE_URL line
        lines = content.split('\n')
        updated_lines = []
        
        for line in lines:
            if line.startswith('DATABASE_URL='):
                updated_lines.append(f'DATABASE_URL={working_url}')
                print(f"📝 Updated DATABASE_URL in .env file")
            else:
                updated_lines.append(line)
        
        # Write back
        with open(env_file, 'w') as f:
            f.write('\n'.join(updated_lines))
        
        return True
    return False

async def main():
    """Test database connections and configure working option."""
    print("🚀 CivicLens Database Connection Test & Configuration")
    print("=" * 60)
    
    # Test PostgreSQL first
    pg_success, pg_result = await test_postgresql_connection()
    
    if pg_success:
        print("\n🎉 SUCCESS: PostgreSQL (Neon) connection working!")
        print("✅ Mobile app and dashboard will share the cloud database")
        return True
    
    print(f"\n⚠️ PostgreSQL failed: {pg_result}")
    
    # Test SQLite fallback
    sqlite_success, sqlite_result = await test_sqlite_fallback()
    
    if sqlite_success:
        print("\n🔄 FALLBACK: Using SQLite for local development")
        print("⚠️ Note: Mobile app and dashboard will use local database")
        print("   For production, ensure PostgreSQL connectivity")
        
        # Update .env file
        await update_env_with_working_db(sqlite_result)
        return True
    
    print(f"\n💥 CRITICAL: Both database connections failed!")
    print("🔧 Troubleshooting needed:")
    print("   1. Check network connectivity")
    print("   2. Verify database credentials")
    print("   3. Install required dependencies (asyncpg, aiosqlite)")
    
    return False

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)