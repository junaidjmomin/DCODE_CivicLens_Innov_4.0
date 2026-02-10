"""Clean up test data from the database"""
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy import text

DB_URL = 'postgresql+asyncpg://neondb_owner:npg_MQI8Ozo2lAvW@ep-rough-heart-ai1xpg8u-pooler.c-4.us-east-1.aws.neon.tech/neondb'

async def cleanup():
    engine = create_async_engine(DB_URL)
    async with AsyncSession(engine) as session:
        # Check what columns exist in funds table
        r = await session.execute(text(
            "SELECT column_name FROM information_schema.columns WHERE table_name='funds'"
        ))
        fund_cols = [row[0] for row in r.fetchall()]
        print(f"Funds columns: {fund_cols}")

        # Test issue IDs to delete (red test.jpg and test script submissions)
        test_ids = [
            'CL-2026-XJ5M8H', 'CL-2026-GUV7Z2', 
            'CL-2026-TESX64', 'CL-2026-R3JJNF',
            'CL-2026-TPT7DU', 'CL-2026-5OY9W9'
        ]

        # Delete from funds if it references issues
        if 'issue_id' in fund_cols:
            # Get issue UUIDs first
            r = await session.execute(text(
                "SELECT id FROM issues WHERE tracking_id = ANY(:ids)"
            ), {'ids': test_ids})
            issue_uuids = [str(row[0]) for row in r.fetchall()]
            if issue_uuids:
                await session.execute(text(
                    "DELETE FROM funds WHERE issue_id = ANY(:ids)"
                ), {'ids': issue_uuids})
                print(f"Deleted funds for {len(issue_uuids)} issues")

        # Delete the test issues
        result = await session.execute(text(
            "DELETE FROM issues WHERE tracking_id = ANY(:ids)"
        ), {'ids': test_ids})
        await session.commit()
        print(f"Deleted {result.rowcount} test issues")

        # Verify remaining
        result = await session.execute(text(
            "SELECT tracking_id, title, image_urls FROM issues ORDER BY created_at DESC LIMIT 5"
        ))
        print("\nRemaining issues:")
        for r in result.fetchall():
            print(f"  {r[0]} | {r[1]} | images={r[2]}")

    await engine.dispose()

asyncio.run(cleanup())
