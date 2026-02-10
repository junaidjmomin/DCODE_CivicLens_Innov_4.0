import asyncio
from app.core.database import async_session_maker
from app.models.ward import Ward
from sqlalchemy import select

async def run():
    async with async_session_maker() as db:
        res = await db.execute(select(Ward).where(Ward.name.like('Navi Mumbai%')))
        wards = res.scalars().all()
        print(f"Navi Mumbai wards: {len(wards)}")
        for w in wards[:10]:
            print(f" - {w.name} ({w.code})")

if __name__ == "__main__":
    asyncio.run(run())
