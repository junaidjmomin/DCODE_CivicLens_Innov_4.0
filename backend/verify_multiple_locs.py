import asyncio
from app.services.ward_service import ward_service
from app.core.database import async_session_maker
from app.models.ward import Ward
from sqlalchemy import select

async def check_locs():
    locs = [
        (19.043598, 72.897912),
        (19.029230, 73.017121)
    ]
    
    async with async_session_maker() as db:
        for lat, lng in locs:
            ward_name = ward_service.get_ward(lat, lng)
            print(f"Coords: {lat}, {lng} -> Ward: {ward_name}")
            if ward_name:
                res = await db.execute(select(Ward).where(Ward.name == ward_name))
                ward = res.scalar_one_or_none()
                if ward:
                    print(f"   [DB Match] {ward.name} (ID: {ward.id})")
                else:
                    print(f"   [DB MISS] No entry for {ward_name}")
            else:
                print("   [OUTSIDE KML]")

if __name__ == "__main__":
    asyncio.run(check_locs())
