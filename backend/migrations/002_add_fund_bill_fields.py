"""
Migration: Add bill extraction fields to funds table

Adds GST/bill-related fields captured from GST bill analysis.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + '/..')

from sqlalchemy import text
from app.core.database import async_session_maker
import asyncio


async def upgrade():
    """Add bill extraction fields to funds table."""
    async with async_session_maker() as session:
        try:
            print("🔄 Starting migration: Add fund bill fields...")

            migrations = [
                "ALTER TABLE funds ADD COLUMN gst_number VARCHAR(32)",
                "ALTER TABLE funds ADD COLUMN bill_date DATETIME",
                "ALTER TABLE funds ADD COLUMN bill_issue_type VARCHAR(50)",
                "ALTER TABLE funds ADD COLUMN bill_total_amount FLOAT",
                "ALTER TABLE funds ADD COLUMN bill_tax_amount FLOAT",
                "ALTER TABLE funds ADD COLUMN bill_items JSON",
                "ALTER TABLE funds ADD COLUMN bill_image_url VARCHAR(500)"
            ]

            for migration_sql in migrations:
                try:
                    await session.execute(text(migration_sql))
                    print(f"✅ Executed: {migration_sql}")
                except Exception as e:
                    if "duplicate column" in str(e).lower() or "already exists" in str(e).lower():
                        print(f"⚠️  Column already exists: {migration_sql}")
                    else:
                        print(f"❌ Error executing: {migration_sql}")
                        print(f"   Error: {e}")
                        raise

            await session.commit()
            print("✅ Migration completed successfully!")
        except Exception as e:
            await session.rollback()
            print(f"❌ Migration failed: {e}")
            raise


async def downgrade():
    """Rollback bill extraction fields."""
    async with async_session_maker() as session:
        try:
            print("🔄 Starting rollback: Remove fund bill fields...")

            rollbacks = [
                "ALTER TABLE funds DROP COLUMN gst_number",
                "ALTER TABLE funds DROP COLUMN bill_date",
                "ALTER TABLE funds DROP COLUMN bill_issue_type",
                "ALTER TABLE funds DROP COLUMN bill_total_amount",
                "ALTER TABLE funds DROP COLUMN bill_tax_amount",
                "ALTER TABLE funds DROP COLUMN bill_items",
                "ALTER TABLE funds DROP COLUMN bill_image_url"
            ]

            for rollback_sql in rollbacks:
                try:
                    await session.execute(text(rollback_sql))
                    print(f"✅ Executed: {rollback_sql}")
                except Exception as e:
                    print(f"⚠️  Error executing: {rollback_sql}")
                    print(f"   Error: {e}")

            await session.commit()
            print("✅ Rollback completed!")
        except Exception as e:
            await session.rollback()
            print(f"❌ Rollback failed: {e}")
            raise


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "downgrade":
        asyncio.run(downgrade())
    else:
        asyncio.run(upgrade())