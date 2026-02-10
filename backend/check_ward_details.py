"""
Check ward details to see what's happening
"""
import asyncio
from sqlalchemy import text
from app.core.database import engine

async def check_ward_details():
    async with engine.begin() as conn:
        # Get the ward IDs from recent issues
        issue_wards_query = text("""
            SELECT DISTINCT ward_id, COUNT(*) as issue_count
            FROM issues 
            WHERE ward_id IS NOT NULL
            GROUP BY ward_id
            ORDER BY issue_count DESC
            LIMIT 5
        """)
        
        issue_wards = await conn.execute(issue_wards_query)
        ward_ids = [row[0] for row in issue_wards.fetchall()]
        
        print("Ward IDs in Issues:")
        print("=" * 70)
        for ward_id in ward_ids:
            # Get ward details
            ward_query = text("""
                SELECT name, code, city
                FROM wards 
                WHERE id = :ward_id
            """)
            ward_result = await conn.execute(ward_query, {"ward_id": ward_id})
            ward = ward_result.fetchone()
            
            if ward:
                print(f"Ward: {ward[0]}")
                print(f"  ID: {ward_id}")
                print(f"  Code: {ward[1]}")
                print(f"  City: {ward[2]}")
            else:
                print(f"⚠️  Ward ID {ward_id} NOT FOUND in wards table!")
            
            # Check if any engineer is assigned to this ward
            eng_query = text("""
                SELECT name, email
                FROM users
                WHERE role = 'engineer' AND assigned_ward_id = :ward_id
            """)
            eng_result = await conn.execute(eng_query, {"ward_id": ward_id})
            engineers = eng_result.fetchall()
            
            if engineers:
                print(f"  ✓ Engineers assigned: {len(engineers)}")
                for eng in engineers[:2]:
                    print(f"    - {eng[0]} ({eng[1]})")
            else:
                print(f"  ✗ NO ENGINEERS assigned to this ward!")
            print()

asyncio.run(check_ward_details())
