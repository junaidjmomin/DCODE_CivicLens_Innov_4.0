"""Debug engineer ward and image issues"""
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy import text

DB_URL = 'postgresql+asyncpg://neondb_owner:npg_MQI8Ozo2lAvW@ep-rough-heart-ai1xpg8u-pooler.c-4.us-east-1.aws.neon.tech/neondb'

async def check():
    engine = create_async_engine(DB_URL)
    async with AsyncSession(engine) as session:
        # Check engineer's ward assignment
        r = await session.execute(text(
            "SELECT id, email, role, assigned_ward_id FROM users WHERE role='engineer' LIMIT 3"
        ))
        print("=== Engineers ===")
        for row in r.fetchall():
            print(f"  {row[1]} | role={row[2]} | assigned_ward={row[3]}")

        # Check issues with wards
        r2 = await session.execute(text(
            "SELECT tracking_id, ward_id, status, image_urls FROM issues ORDER BY created_at DESC LIMIT 10"
        ))
        print("\n=== Recent Issues ===")
        for row in r2.fetchall():
            print(f"  {row[0]} | ward={row[1]} | status={row[2]} | images={'YES' if row[3] else 'EMPTY'} ({row[3]})")

        # Check upload dirs
        import os
        uploads = "uploads"
        if os.path.exists(uploads):
            latest = sorted(os.listdir(uploads), key=lambda d: os.path.getmtime(os.path.join(uploads, d)), reverse=True)[:5]
            print(f"\n=== Latest upload dirs ===")
            for d in latest:
                files = os.listdir(os.path.join(uploads, d))
                print(f"  {d}: {files}")

    await engine.dispose()

asyncio.run(check())
