"""
Quick check for ward assignments
"""
import asyncio
from sqlalchemy import text
from app.core.database import engine

async def check_ward_assignment():
    async with engine.begin() as conn:
        # Check if issues have ward_id
        query = text("""
            SELECT 
                tracking_id,
                ward_id,
                reporter_id,
                status,
                created_at
            FROM issues 
            ORDER BY created_at DESC 
            LIMIT 5
        """)
        
        result = await conn.execute(query)
        issues = result.fetchall()
        
        print("Recent Issues Ward Assignment:")
        print("=" * 70)
        for issue in issues:
            ward_status = "✓ Has ward" if issue[1] else "✗ NO WARD"
            print(f"{issue[0]}: {ward_status}")
            print(f"  Ward ID: {issue[1]}")
            print()
        
        # Check engineer ward assignments  
        eng_query = text("""
            SELECT 
                name,
                email,
                assigned_ward_id
            FROM users
            WHERE role = 'engineer'
            LIMIT 5
        """)
        
        eng_result = await conn.execute(eng_query)
        engineers = eng_result.fetchall()
        
        print("\nEngineer Ward Assignments:")
        print("=" * 70)
        for eng in engineers:
            ward_status = "✓ Assigned" if eng[2] else "✗ NO ASSIGNMENT"
            print(f"{eng[0]}: {ward_status}")
            print(f"  Email: {eng[1]}")
            print(f"  Ward: {eng[2]}")
            print()

asyncio.run(check_ward_assignment())
