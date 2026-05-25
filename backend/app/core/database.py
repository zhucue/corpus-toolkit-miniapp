from collections.abc import AsyncGenerator

from sqlalchemy import inspect
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings
from app.models import Base


def _connect_args(database_url: str) -> dict[str, bool]:
    if database_url.startswith("sqlite"):
        return {"check_same_thread": False}
    return {}


engine: AsyncEngine = create_async_engine(
    settings.database_url,
    echo=False,
    future=True,
    connect_args=_connect_args(settings.database_url),
)

AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


async def create_database_schema() -> None:
    async with engine.begin() as connection:
        if settings.database_url.startswith("sqlite"):
            required_columns = {"domain", "replacement_suggestions"}

            def has_current_resource_schema(sync_connection: Connection) -> bool:
                inspector = inspect(sync_connection)
                if "resources" not in inspector.get_table_names():
                    return True
                columns = {column["name"] for column in inspector.get_columns("resources")}
                return required_columns.issubset(columns)

            schema_is_current = await connection.run_sync(has_current_resource_schema)
            if not schema_is_current:
                await connection.run_sync(Base.metadata.drop_all)
        await connection.run_sync(Base.metadata.create_all)


async def drop_database_schema() -> None:
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
