
import asyncio
from app.core.database import async_session_maker
from app.models.user import User
from app.models.ward import Ward
from app.models.issue import Issue
from sqlalchemy import select, func

async def check_db():
    async with async_session_maker() as db:
        try:
            user_count = await db.scalar(select(func.count()).select_from(User))
            ward_count = await db.scalar(select(func.count()).select_from(Ward))
            issue_count = await db.scalar(select(func.count()).select_from(Issue))
            
            print(f"User count: {user_count}")
            print(f"Ward count: {ward_count}")
            print(f"Issue count: {issue_count}")
            
            if user_count > 0 and ward_count > 0:
                print("Database seems to be SEEDED.")
            else:
                print("Database seems to be EMPTY or NOT SEEDED.")
        except Exception as e:
            print(f"Error checking database: {e}")

if __name__ == "__main__":
    import sys
    import os
    sys.path.append(os.getcwd())
    asyncio.run(check_db())
