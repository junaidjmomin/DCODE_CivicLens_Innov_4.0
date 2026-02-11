
import asyncio
from sqlalchemy import delete
from app.core.database import async_session_maker
from app.models.issue import Issue
from app.models.fund import Fund

async def delete_issue(tracking_id):
    async with async_session_maker() as db:
        # First find the issue to get its ID
        from sqlalchemy import select
        result = await db.execute(select(Issue).where(Issue.tracking_id == tracking_id))
        issue = result.scalar_one_or_none()
        
        if not issue:
            print(f"❌ Issue {tracking_id} not found.")
            return

        # Delete related funds first
        await db.execute(delete(Fund).where(Fund.issue_id == issue.id))
        
        # Delete the issue
        await db.execute(delete(Issue).where(Issue.id == issue.id))
        
        await db.commit()
        print(f"✅ Issue {tracking_id} and related data deleted successfully.")

if __name__ == "__main__":
    asyncio.run(delete_issue("CL-2026-17Q13B"))
