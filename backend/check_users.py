import asyncio
from app.core.database import async_session_maker
from app.models.user import User
from sqlalchemy import select

async def check():
    async with async_session_maker() as db:
        res = await db.execute(select(User))
        users = res.scalars().all()
        print(f"Total users: {len(users)}")
        for u in users:
            print(f" - {u.email} ({u.role})")

if __name__ == "__main__":
    asyncio.run(check())
