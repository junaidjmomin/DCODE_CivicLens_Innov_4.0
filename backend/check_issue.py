import asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.models.issue import Issue

async def check():
    engine = create_async_engine('postgresql+asyncpg://neondb_owner:npg_MQI8Ozo2lAvW@ep-rough-heart-ai1xpg8u-pooler.c-4.us-east-1.aws.neon.tech/neondb')
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        result = await session.execute(select(Issue).where(Issue.tracking_id == 'CL-2026-WK3BHW'))
        issue = result.scalar_one_or_none()
        
        if issue:
            print(f"❌ Issue CL-2026-WK3BHW still exists:")
            print(f"   ID: {issue.id}")
            print(f"   Type: {issue.issue_type}")
            print(f"   Status: {issue.status}")
        else:
            print("✅ Issue CL-2026-WK3BHW has been deleted successfully")
    
    await engine.dispose()

asyncio.run(check())
