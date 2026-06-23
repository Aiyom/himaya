import re
from collections.abc import AsyncGenerator
from contextvars import ContextVar

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings

_tenant_schema: ContextVar[str | None] = ContextVar("_tenant_schema", default=None)

TENANT_SCHEMA_RE = re.compile(r"^tenant_[a-z0-9]{6,32}$")


class Base(DeclarativeBase):
    pass


class PublicBase(DeclarativeBase):
    pass


def set_tenant_schema(schema: str) -> str:
    if not TENANT_SCHEMA_RE.match(schema):
        raise ValueError(f"Invalid tenant schema: {schema}")
    _tenant_schema.set(schema)
    return schema


def get_tenant_schema() -> str | None:
    return _tenant_schema.get()


def create_engine_and_session():
    settings = get_settings()
    engine = create_async_engine(
        settings.DATABASE_URL,
        pool_size=settings.DATABASE_POOL_SIZE,
        pool_pre_ping=True,
        echo=settings.DEBUG,
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    @event.listens_for(engine.sync_engine, "before_cursor_execute")
    def _set_search_path(conn, cursor, statement, parameters, context, executemany):
        schema = _tenant_schema.get(None)
        if schema and TENANT_SCHEMA_RE.match(schema):
            cursor.execute(f"SET search_path TO {schema}, public")

    return engine, session_factory


async def get_public_schema_session() -> AsyncGenerator[AsyncSession, None]:
    settings = get_settings()
    engine = create_async_engine(settings.DATABASE_URL, pool_pre_ping=True)
    async_session = async_sessionmaker(engine, expire_on_commit=False)
    async with async_session() as session:
        await session.execute(text("SET search_path TO public"))
        yield session
