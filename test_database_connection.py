#!/usr/bin/env python3
"""
Test Database Connection for CivicLens Backend

This script tests the SQLite database connection and table creation.
"""

import asyncio
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv("backend/.env")

# Add backend to path
sys.path.append(str(Path(__file__).parent / "backend"))

from backend.app.core.database import engine, Base
from backend.app.core.config import settings
from sqlalchemy import text

# Import models to register them with Base.metadata
from backend.app.models import User, Issue, Ward, Fund, IssueUpdate

async def test_database_connection():
    """Test database connection and table creation."""
    print("🔍 Testing CivicLens Database Connection")
    print("=" * 40)
    
    print(f"📊 Database URL: {settings.database_url}")
    
    try:
        # Test connection
        print("🔗 Testing database connection...")
        async with engine.begin() as conn:
            # Test basic connection
            result = await conn.execute(text("SELECT 1 as test"))
            test_value = result.scalar()
            print(f"✅ Connection successful! Test query returned: {test_value}")
            
            # Create tables
            print("🏗️ Creating database tables...")
            await conn.run_sync(Base.metadata.create_all)
            print("✅ Database tables created successfully!")
            
            # List tables (SQLite specific)
            if "sqlite" in settings.database_url.lower():
                result = await conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
                tables = [row[0] for row in result.fetchall()]
                print(f"📋 Created tables: {', '.join(tables) if tables else 'None'}")
        
        print("\n🎉 Database connection test PASSED!")
        return True
        
    except Exception as e:
        print(f"\n❌ Database connection test FAILED: {e}")
        print(f"🔧 Error type: {type(e).__name__}")
        
        # Provide troubleshooting tips
        print("\n🛠️ Troubleshooting tips:")
        if "sqlite" in settings.database_url.lower():
            print("   - Make sure aiosqlite is installed: pip install aiosqlite")
            print("   - Check if the database file path is writable")
            print("   - Verify the DATABASE_URL format: sqlite+aiosqlite:///./civiclens.db")
        else:
            print("   - Check if the database server is running")
            print("   - Verify connection credentials")
            print("   - Test network connectivity to database host")
        
        return False
    
    finally:
        # Clean up
        await engine.dispose()

if __name__ == "__main__":
    success = asyncio.run(test_database_connection())
    sys.exit(0 if success else 1)