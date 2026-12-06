"""Configuración de SQLAlchemy asíncrono."""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from tutor.config.settings import get_settings

settings = get_settings()
engine = create_async_engine(settings.database_url, future=True)
session_factory = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Entrega una sesión por solicitud HTTP."""

    async with session_factory() as session:
        yield session
