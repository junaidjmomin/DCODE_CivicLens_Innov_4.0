"""
Test if SQLAlchemy is loading assigned_ward_id properly
"""
import asyncio
from sqlalchemy import select
from app.core.database import engine, AsyncSession
from app.models.user import User

async def test_user_loading():
    async with AsyncSession(engine) as db:
        # Load the engineer
        result = await db.execute(
            select(User).where(User.email == "engineer.nm098_97@civiclens.com")
        )
        user = result.scalar_one_or_none()
        
        if user:
            print("User loaded:")
            print(f"  ID: {user.id}")
            print(f"  Name: {user.name}")
            print(f"  Email: {user.email}")
            print(f"  Role: {user.role}")
            print(f"  assigned_ward_id: {user.assigned_ward_id}")
            print(f"  assigned_ward_id type: {type(user.assigned_ward_id)}")
            
            # Try to access it again after commit
            await db.commit()
            
            print("\nAfter commit:")
            print(f"  assigned_ward_id: {user.assigned_ward_id}")
            print(f"  assigned_ward_id type: {type(user.assigned_ward_id)}")
        else:
            print("User not found!")

asyncio.run(test_user_loading())
