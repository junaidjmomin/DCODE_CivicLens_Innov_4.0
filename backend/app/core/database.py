"""
CivicLens Database Configuration

Async SQLAlchemy engine and session management with SQLite for development.
"""


from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

from app.core.config import settings

# Use async database URL from settings
DATABASE_URL = settings.async_database_url

# Determine connection arguments based on database type
connect_args = {}
if "postgresql" in DATABASE_URL:
    # For PostgreSQL with SSL requirements
    connect_args = {
        "ssl": "require",
        "server_settings": {
            "application_name": "civiclens_backend"
        }
    }
elif "sqlite" in DATABASE_URL:
    connect_args = {"check_same_thread": False}

# Create async engine
engine = create_async_engine(
    DATABASE_URL,
    echo=settings.debug,
    connect_args=connect_args
)

# Async session factory
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)

# Base class for models
Base = declarative_base()


async def get_db() -> AsyncSession:
    """Dependency to get database session."""
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
