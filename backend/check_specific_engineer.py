"""
Check the actual assigned_ward_id for a specific engineer in the database
"""
import asyncio
from sqlalchemy import text
from app.core.database import engine

async def check_engineer_ward():
    async with engine.begin() as conn:
        # Query the engineer directly
        query = text("""
            SELECT 
                id,
                name,
                email,
                role,
                assigned_ward_id
            FROM users 
            WHERE email = 'engineer.nm098_97@civiclens.com'
        """)
        
        result = await conn.execute(query)
        user = result.fetchone()
        
        if user:
            print("Engineer found in database:")
            print(f"  ID: {user[0]}")
            print(f"  Name: {user[1]}")
            print(f"  Email: {user[2]}")
            print(f"  Role: {user[3]}")
            print(f"  assigned_ward_id: {user[4]}")
            
            if user[4]:
                # Get the ward details
                ward_query = text("""
                    SELECT name, code
                    FROM wards
                    WHERE id = :ward_id
                """)
                ward_result = await conn.execute(ward_query, {"ward_id": user[4]})
                ward = ward_result.fetchone()
                
                if ward:
                    print(f"\n  Ward details:")
                    print(f"    Name: {ward[0]}")
                    print(f"    Code: {ward[1]}")
            else:
                print(f"\n  ⚠️ assigned_ward_id is NULL in database!")
        else:
            print("Engineer not found!")

asyncio.run(check_engineer_ward())
