"""
Migration: Fix Engineer Roles
==============================

This migration fixes the engineer role inconsistency where ward engineers
were created with role='official' but the login endpoint expects role='engineer'.

Run this script to update existing engineers in the database.
"""

import asyncio
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import async_session_maker
from app.models.user import User


async def migrate():
    """Update users with official role who have assigned_ward_id to engineer role."""
    print("🔧 Starting engineer role migration...")
    
    async with async_session_maker() as db:
        # Find all users with role='official' who have an assigned_ward_id
        # These are ward engineers that were incorrectly created with 'official' role
        result = await db.execute(
            select(User).where(
                User.role == "official",
                User.assigned_ward_id.isnot(None)
            )
        )
        engineers_to_update = result.scalars().all()
        
        if not engineers_to_update:
            print("✅ No engineers need role update. Database is already correct.")
            return
        
        print(f"📋 Found {len(engineers_to_update)} engineers to update:")
        
        for eng in engineers_to_update:
            print(f"   - {eng.email} (ward_id: {eng.assigned_ward_id})")
            eng.role = "engineer"
        
        await db.commit()
        print(f"✅ Successfully updated {len(engineers_to_update)} engineer roles from 'official' to 'engineer'")


async def rollback():
    """Rollback: Change engineer roles back to official for ward engineers."""
    print("🔄 Rolling back engineer role migration...")
    
    async with async_session_maker() as db:
        result = await db.execute(
            select(User).where(
                User.role == "engineer",
                User.assigned_ward_id.isnot(None)
            )
        )
        engineers_to_rollback = result.scalars().all()
        
        if not engineers_to_rollback:
            print("✅ No engineers need rollback.")
            return
        
        print(f"📋 Found {len(engineers_to_rollback)} engineers to rollback:")
        
        for eng in engineers_to_rollback:
            print(f"   - {eng.email}")
            eng.role = "official"
        
        await db.commit()
        print(f"✅ Successfully rolled back {len(engineers_to_rollback)} engineer roles")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "rollback":
        asyncio.run(rollback())
    else:
        asyncio.run(migrate())
