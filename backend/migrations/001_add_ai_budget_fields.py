"""
Migration: Add AI-powered fields to Budget and FundDisbursement models

This migration adds new AI analysis fields to support enhanced budget management
with Gemini 2.5 Flash and LLaMA integration.

Run this migration after updating the models to add the new columns.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)) + '/..')

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import engine, async_session_maker
import asyncio


async def upgrade():
    """Add new AI-powered fields to existing tables."""
    
    async with async_session_maker() as session:
        try:
            print("🔄 Starting migration: Add AI-powered budget fields...")
            
            # Add new fields to budgets table
            budget_migrations = [
                "ALTER TABLE budgets ADD COLUMN ai_spending_prediction JSON",
                "ALTER TABLE budgets ADD COLUMN efficiency_score FLOAT",
                "ALTER TABLE budgets ADD COLUMN governance_rating FLOAT", 
                "ALTER TABLE budgets ADD COLUMN last_ai_analysis DATETIME"
            ]
            
            # Add new fields to fund_disbursements table
            disbursement_migrations = [
                "ALTER TABLE fund_disbursements ADD COLUMN gemini_quality_score FLOAT",
                "ALTER TABLE fund_disbursements ADD COLUMN llama_governance_score FLOAT",
                "ALTER TABLE fund_disbursements ADD COLUMN cost_breakdown JSON",
                "ALTER TABLE fund_disbursements ADD COLUMN verification_images JSON"
            ]
            
            all_migrations = budget_migrations + disbursement_migrations
            
            for migration_sql in all_migrations:
                try:
                    await session.execute(text(migration_sql))
                    print(f"✅ Executed: {migration_sql}")
                except Exception as e:
                    # Column might already exist, check if it's a duplicate column error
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
    """Remove AI-powered fields (rollback migration)."""
    
    async with async_session_maker() as session:
        try:
            print("🔄 Starting rollback: Remove AI-powered budget fields...")
            
            # Remove fields from budgets table
            budget_rollbacks = [
                "ALTER TABLE budgets DROP COLUMN ai_spending_prediction",
                "ALTER TABLE budgets DROP COLUMN efficiency_score",
                "ALTER TABLE budgets DROP COLUMN governance_rating",
                "ALTER TABLE budgets DROP COLUMN last_ai_analysis"
            ]
            
            # Remove fields from fund_disbursements table
            disbursement_rollbacks = [
                "ALTER TABLE fund_disbursements DROP COLUMN gemini_quality_score",
                "ALTER TABLE fund_disbursements DROP COLUMN llama_governance_score", 
                "ALTER TABLE fund_disbursements DROP COLUMN cost_breakdown",
                "ALTER TABLE fund_disbursements DROP COLUMN verification_images"
            ]
            
            all_rollbacks = budget_rollbacks + disbursement_rollbacks
            
            for rollback_sql in all_rollbacks:
                try:
                    await session.execute(text(rollback_sql))
                    print(f"✅ Executed: {rollback_sql}")
                except Exception as e:
                    print(f"⚠️  Error executing: {rollback_sql}")
                    print(f"   Error: {e}")
                    # Continue with other rollbacks
            
            await session.commit()
            print("✅ Rollback completed!")
            
        except Exception as e:
            await session.rollback()
            print(f"❌ Rollback failed: {e}")
            raise


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "downgrade":
        asyncio.run(downgrade())
    else:
        asyncio.run(upgrade())