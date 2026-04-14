"""Database configuration and session management"""
from typing import AsyncGenerator

from pydantic import Field
from pydantic_settings import BaseSettings
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine


class DatabaseSettings(BaseSettings):
    """Database configuration.

    Environment variables:
        DATABASE_URL: PostgreSQL connection URL (async driver)
                      Format: postgresql+asyncpg://user:pass@host:port/db
    """

    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/daily_hot_article",
        alias="DATABASE_URL",
    )

    class Config:
        env_file = ".env"
        case_sensitive = False


# Global engine and session factory
_engine = None
_session_factory = None


def get_database_settings() -> DatabaseSettings:
    """Get database settings from environment.

    Returns:
        DatabaseSettings instance
    """
    return DatabaseSettings()


def get_engine(database_url: str | None = None):
    """Get or create the async engine.

    Args:
        database_url: Override database URL

    Returns:
        SQLAlchemy async engine
    """
    global _engine
    if _engine is None:
        settings = get_database_settings()
        url = database_url or settings.database_url
        _engine = create_async_engine(url, echo=False)
    return _engine


def get_session_factory(database_url: str | None = None):
    """Get or create the session factory.

    Args:
        database_url: Override database URL

    Returns:
        AsyncSessionmaker
    """
    global _session_factory
    if _session_factory is None:
        engine = get_engine(database_url)
        _session_factory = async_sessionmaker(
            engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return _session_factory


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for database session.

    Yields:
        AsyncSession for use in route handlers

    Example:
        @app.get("/users")
        async def get_users(session: AsyncSession = Depends(get_db_session)):
            ...
    """
    factory = get_session_factory()
    async with factory() as session:
        yield session


async def close_db_connection():
    """Close database connections on app shutdown.

    Call this on application shutdown to properly dispose
    of the engine and release connections.
    """
    global _engine
    if _engine is not None:
        await _engine.dispose()
        _engine = None