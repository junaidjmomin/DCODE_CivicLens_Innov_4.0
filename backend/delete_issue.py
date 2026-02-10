"""
Delete an issue by tracking ID from the database.
"""
import asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import models
from app.models.issue import Issue
from app.core.database import Base

async def delete_issue_by_tracking_id(tracking_id: str):
    """Delete an issue by tracking ID."""
    
    # Get database URL from environment
    database_url = os.getenv('DATABASE_URL')
    
    if not database_url:
        print("❌ DATABASE_URL not found in .env")
        return False
    
    # Convert postgresql:// to postgresql+asyncpg:// for async support
    if database_url.startswith('postgresql://'):
        database_url = database_url.replace('postgresql://', 'postgresql+asyncpg://', 1)
    
    # Remove sslmode query parameter if present (asyncpg doesn't support it in URL)
    if '?sslmode=' in database_url:
        database_url = database_url.split('?sslmode=')[0]
    
    # Create async engine
    engine = create_async_engine(database_url, echo=False)
    
    # Create async session
    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    
    try:
        async with async_session() as session:
            # Find the issue
            result = await session.execute(
                select(Issue).where(Issue.tracking_id == tracking_id)
            )
            issue = result.scalar_one_or_none()
            
            if not issue:
                print(f"❌ Issue with tracking ID '{tracking_id}' not found")
                return False
            
            # Delete the issue
            await session.delete(issue)
            await session.commit()
            
            print(f"✅ Issue '{tracking_id}' deleted successfully")
            print(f"   Title: {issue.title}")
            print(f"   Type: {issue.issue_type}")
            print(f"   Status: {issue.status}")
            return True
            
    except Exception as e:
        print(f"❌ Error deleting issue: {str(e)}")
        return False
    finally:
        await engine.dispose()

async def main():
    # The tracking ID to delete
    tracking_id = "CL 2026 WK3BHW"
    
    print(f"🗑️  Attempting to delete issue: {tracking_id}")
    print("-" * 50)
    
    success = await delete_issue_by_tracking_id(tracking_id)
    
    if not success:
        # Try alternative formats
        print("\nTrying alternative tracking ID formats...")
        alternatives = [
            "cl 2026 wk3bhw",
            "CL-2026-WK3BHW",
            "cl-2026-wk3bhw",
        ]
        
        for alt_id in alternatives:
            print(f"\nTrying: {alt_id}")
            if await delete_issue_by_tracking_id(alt_id):
                break

if __name__ == "__main__":
    asyncio.run(main())
