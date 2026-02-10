import asyncio
from app.services.ward_service import ward_service
from app.core.database import async_session_maker
from app.models.ward import Ward
from sqlalchemy import select

async def check_loc():
    lat, lng = 19.029230, 73.017121
    ward_name = ward_service.get_ward(lat, lng)
    print(f"Coordinates: {lat}, {lng}")
    print(f"Ward Name from KML: {ward_name}")
    
    if ward_name:
        async with async_session_maker() as db:
            res = await db.execute(select(Ward).where(Ward.name == ward_name))
            ward = res.scalar_one_or_none()
            if ward:
                print(f"Found in DB: {ward.name} (Code: {ward.code})")
            else:
                print("NOT FOUND IN DB")
    else:
        print("OUTSIDE KML BOUNDARIES")

if __name__ == "__main__":
    asyncio.run(check_loc())
