import re
from collections.abc import AsyncGenerator
from contextlib import contextmanager
from contextvars import ContextVar, Token

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings

_tenant_schema: ContextVar[str | None] = ContextVar("_tenant_schema", default=None)

TENANT_SCHEMA_RE = re.compile(r"^tenant_[a-z0-9]{6,32}$")


class Base(DeclarativeBase):
    """Base for per-tenant tables (live in the tenant's own schema)."""
    pass


class PublicBase(DeclarativeBase):
    """Base for shared tables (live in the public schema: tenants, users, etc.)."""
    pass


def set_tenant_schema(schema: str) -> str:
    """Validate and set the active tenant schema for this async context."""
    if not TENANT_SCHEMA_RE.match(schema):
        raise ValueError(f"Invalid tenant schema: {schema}")
    _tenant_schema.set(schema)
    return schema


def get_tenant_schema() -> str | None:
    """Return the currently active tenant schema, or None."""
    return _tenant_schema.get()


@contextmanager
def tenant_schema_context(schema: str):
    """Context manager that sets the tenant schema and resets it on exit.

    Ensures the prior ContextVar value is restored even if an exception is raised,
    preventing schema leakage between requests in the same async task.

    Note: We validate via TENANT_SCHEMA_RE directly (not set_tenant_schema) so that
    we perform a single ContextVar.set() and capture the token that points back to
    the exact prior state. A double-set (validate-then-set) would make reset()
    restore the intermediate state, not the original.
    """
    if not TENANT_SCHEMA_RE.match(schema):
        raise ValueError(f"Invalid tenant schema: {schema}")
    token: Token = _tenant_schema.set(schema)
    try:
        yield
    finally:
        _tenant_schema.reset(token)


# ---------------------------------------------------------------------------
# Module-level singletons — created once at import/startup, not per-request.
# ---------------------------------------------------------------------------
_public_engine = None
_public_session_factory = None


def _get_public_engine_and_factory():
    """Return (engine, session_factory) for the public schema, creating them once."""
    global _public_engine, _public_session_factory
    if _public_engine is None:
        settings = get_settings()
        _public_engine = create_async_engine(
            settings.DATABASE_URL,
            pool_size=settings.DATABASE_POOL_SIZE,
            pool_pre_ping=True,
            echo=settings.DEBUG,
        )
        _public_session_factory = async_sessionmaker(_public_engine, expire_on_commit=False)
    return _public_engine, _public_session_factory


def create_engine_and_session():
    """Create the tenant-routing engine and session factory.

    The returned engine attaches a before_cursor_execute event that sets the
    PostgreSQL search_path to the active tenant schema before each query.
    This engine is separate from the public-schema engine to avoid search_path conflicts.
    """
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
    """FastAPI dependency that yields a session pinned to the public schema.

    Reuses a module-level engine singleton so each request does not create
    a new connection pool.
    """
    _, session_factory = _get_public_engine_and_factory()
    async with session_factory() as session:
        await session.execute(text("SET search_path TO public"))
        yield session
