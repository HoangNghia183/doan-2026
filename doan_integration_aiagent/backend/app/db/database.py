from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.config import settings

# Create async engine
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,  # Disable SQL logs
    future=True,
)

# Create async session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Base class for models
Base = declarative_base()


async def _run_column_migrations(conn):
    """Add new columns to existing tables (idempotent via IF NOT EXISTS)."""
    migrations = [
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS phone VARCHAR(50)",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS address TEXT",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS facebook_url VARCHAR(500)",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS avatar_url VARCHAR(1000)",
    ]
    from sqlalchemy import text
    for stmt in migrations:
        try:
            await conn.execute(text(stmt))
        except Exception:
            pass  # Column may already exist or table not yet created


async def init_db():
    """Initialize database"""
    async with engine.begin() as conn:
        # Import all models here to ensure they are registered
        from app.models import user, organization, product, conversation, message
        from app.models import prompt, api_usage, knowledge_base, canned_response
        from app.models import business_hours, customer
        
        # Create all tables
        await conn.run_sync(Base.metadata.create_all)

        # Apply incremental column migrations for existing tables
        await _run_column_migrations(conn)


async def get_db():
    """Dependency for getting database session"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
