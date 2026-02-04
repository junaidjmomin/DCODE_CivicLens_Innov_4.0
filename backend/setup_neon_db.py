import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
from app.models.user import Base as UserBase
from app.models.issue import Base as IssueBase
from app.models.ward import Base as WardBase
from app.models.fund import Base as FundBase
from app.models.budget import Base as BudgetBase

async def create_all_tables():
    """Create all database tables in Neon"""
    print("🔧 Setting up Neon database...")
    
    # Create async engine
    engine = create_async_engine(
        settings.async_database_url,
        echo=True
    )
    
    try:
        # Create all tables
        async with engine.begin() as conn:
            print("\n🏗️  Creating all tables...")
            
            # Drop all tables first (if any exist)
            await conn.run_sync(UserBase.metadata.drop_all)
            await conn.run_sync(IssueBase.metadata.drop_all)
            await conn.run_sync(WardBase.metadata.drop_all)
            await conn.run_sync(FundBase.metadata.drop_all)
            await conn.run_sync(BudgetBase.metadata.drop_all)
            
            # Create all tables
            await conn.run_sync(UserBase.metadata.create_all)
            await conn.run_sync(IssueBase.metadata.create_all)
            await conn.run_sync(WardBase.metadata.create_all)
            await conn.run_sync(FundBase.metadata.create_all)
            await conn.run_sync(BudgetBase.metadata.create_all)
            
        print("✅ All tables created successfully!")
        
        # Verify tables were created
        async with engine.connect() as conn:
            from sqlalchemy import text
            result = await conn.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
                ORDER BY table_name;
            """))
            tables = await result.fetchall()
            
            print(f"\n📋 Created tables ({len(tables)}):")
            for table in tables:
                print(f"   ✓ {table[0]}")
                
        await engine.dispose()
        return True
        
    except Exception as e:
        print(f"\n❌ Error creating tables: {e}")
        import traceback
        traceback.print_exc()
        await engine.dispose()
        return False

if __name__ == "__main__":
    success = asyncio.run(create_all_tables())
    exit(0 if success else 1)
