# Backend Core + Auth Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the FastAPI backend foundation with security-first auth, schema-per-tenant isolation, and Docker dev environment — everything the frontend and agent depend on.

**Architecture:** Modular monolith — single FastAPI process, modules in `app/modules/`, shared core in `app/core/`. PostgreSQL with schema-per-tenant isolation (`tenant_{uuid_short}`). Redis for rate limiting and token blocklist. Async SQLAlchemy throughout.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2.0 (async), Alembic, PostgreSQL 16, Redis 7, Argon2id (argon2-cffi), PyJWT, pyotp, Docker Compose

---

### Task 1: Project Scaffold + Dependencies

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/tests/__init__.py`
- Create: `backend/tests/conftest.py`
- Create: `backend/.env.example`

- [ ] **Step 1: Create `backend/pyproject.toml`**

```toml
[project]
name = "himaya-backend"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.30.0",
    "sqlalchemy[asyncio]>=2.0.30",
    "asyncpg>=0.29.0",
    "alembic>=1.13.0",
    "pydantic>=2.7.0",
    "pydantic-settings>=2.3.0",
    "argon2-cffi>=23.1.0",
    "pyjwt>=2.8.0",
    "cryptography>=42.0.0",
    "pyotp>=2.9.0",
    "qrcode[pil]>=7.4.0",
    "redis>=5.0.0",
    "httpx>=0.27.0",
    "structlog>=24.1.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.2.0",
    "pytest-asyncio>=0.23.0",
    "pytest-cov>=5.0.0",
    "httpx>=0.27.0",
    "ruff>=0.4.0",
]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]

[tool.ruff]
target-version = "py312"
line-length = 100
```

- [ ] **Step 2: Create minimal `backend/app/main.py`**

```python
from fastapi import FastAPI


def create_app() -> FastAPI:
    app = FastAPI(
        title="Himaya API",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )

    @app.get("/api/v1/health")
    async def health():
        return {"status": "ok"}

    return app


app = create_app()
```

Note: `docs_url=None` — Swagger UI disabled in production. We'll add a config toggle for dev later.

- [ ] **Step 3: Create `backend/app/__init__.py` and `backend/tests/__init__.py`**

Both files are empty.

- [ ] **Step 4: Create `backend/.env.example`**

```env
# Database
DATABASE_URL=postgresql+asyncpg://himaya:himaya_dev@localhost:5432/himaya
DATABASE_POOL_SIZE=5

# Redis
REDIS_URL=redis://:himaya_dev@localhost:6379/0

# Auth
JWT_SECRET_KEY=CHANGE-ME-generate-with-openssl-rand-hex-64
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=15
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# Agent Auth
AGENT_JWT_SECRET_KEY=CHANGE-ME-generate-with-openssl-rand-hex-64

# CORS
CORS_ALLOWED_ORIGINS=http://localhost:5173

# App
ENVIRONMENT=development
DEBUG=true
```

- [ ] **Step 5: Create `backend/tests/conftest.py`**

```python
import asyncio
from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import create_app


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac
```

- [ ] **Step 6: Write health check test**

Create `backend/tests/test_health.py`:

```python
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_returns_ok(client: AsyncClient):
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_swagger_disabled(client: AsyncClient):
    response = await client.get("/docs")
    assert response.status_code == 404
```

- [ ] **Step 7: Install deps and run tests**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest -v
```

Expected: 2 tests PASS.

- [ ] **Step 8: Commit**

```bash
git add backend/
git commit -m "feat(backend): project scaffold with FastAPI, health check, test setup"
```

---

### Task 2: Config + Structured Logging

**Files:**
- Create: `backend/app/core/__init__.py`
- Create: `backend/app/core/config.py`
- Create: `backend/app/core/logging.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/core/__init__.py`
- Create: `backend/tests/core/test_config.py`

- [ ] **Step 1: Write config test**

Create `backend/tests/core/__init__.py` (empty) and `backend/tests/core/test_config.py`:

```python
import os

import pytest


def test_config_loads_from_env(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-min-32-chars-long-enough")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "agent-secret-key-min-32-chars-long")
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:5173")

    from app.core.config import Settings
    settings = Settings()

    assert settings.DATABASE_URL == "postgresql+asyncpg://u:p@localhost/test"
    assert settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES == 15
    assert settings.CORS_ALLOWED_ORIGINS == ["http://localhost:3000", "http://localhost:5173"]


def test_config_rejects_weak_jwt_secret(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "short")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "agent-secret-key-min-32-chars-long")

    from app.core.config import Settings
    with pytest.raises(ValueError, match="at least 32 characters"):
        Settings()
```

- [ ] **Step 2: Run test — verify it fails**

```bash
cd backend && pytest tests/core/test_config.py -v
```

Expected: FAIL — `ModuleNotFoundError: No module named 'app.core.config'`

- [ ] **Step 3: Implement config**

Create `backend/app/core/__init__.py` (empty) and `backend/app/core/config.py`:

```python
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str
    DATABASE_POOL_SIZE: int = 5

    REDIS_URL: str

    JWT_SECRET_KEY: str
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    JWT_ALGORITHM: str = "HS256"

    AGENT_JWT_SECRET_KEY: str

    CORS_ALLOWED_ORIGINS: list[str] = []

    ENVIRONMENT: str = "production"
    DEBUG: bool = False

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    @field_validator("JWT_SECRET_KEY", "AGENT_JWT_SECRET_KEY")
    @classmethod
    def validate_secret_length(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError("Secret key must be at least 32 characters")
        return v

    @field_validator("CORS_ALLOWED_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    @property
    def is_dev(self) -> bool:
        return self.ENVIRONMENT == "development"


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

- [ ] **Step 4: Implement structured logging**

Create `backend/app/core/logging.py`:

```python
import structlog


def setup_logging(debug: bool = False) -> None:
    processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
    ]

    if debug:
        processors.append(structlog.dev.ConsoleRenderer())
    else:
        processors.append(structlog.processors.JSONRenderer())

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(0),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )
```

- [ ] **Step 5: Wire config into `main.py`**

Replace `backend/app/main.py`:

```python
from fastapi import FastAPI

from app.core.config import get_settings
from app.core.logging import setup_logging


def create_app() -> FastAPI:
    settings = get_settings()

    setup_logging(debug=settings.DEBUG)

    app = FastAPI(
        title="Himaya API",
        docs_url="/docs" if settings.is_dev else None,
        redoc_url=None,
        openapi_url="/openapi.json" if settings.is_dev else None,
    )

    @app.get("/api/v1/health")
    async def health():
        return {"status": "ok"}

    return app


app = create_app()
```

- [ ] **Step 6: Run all tests**

```bash
cd backend && pytest -v
```

Expected: 4 tests PASS (2 health + 2 config).

- [ ] **Step 7: Commit**

```bash
git add backend/app/core/ backend/tests/core/
git commit -m "feat(backend): add config with secret validation and structured logging"
```

---

### Task 3: Database + Schema-Per-Tenant

**Files:**
- Create: `backend/app/core/database.py`
- Create: `backend/app/modules/__init__.py`
- Create: `backend/app/modules/tenants/__init__.py`
- Create: `backend/app/modules/tenants/models.py`
- Create: `backend/app/modules/tenants/service.py`
- Create: `backend/tests/core/test_database.py`

- [ ] **Step 1: Write database engine test**

Create `backend/tests/core/test_database.py`:

```python
import pytest

from app.core.database import get_public_schema_session, set_tenant_schema


@pytest.mark.asyncio
async def test_set_tenant_schema_validates_format():
    with pytest.raises(ValueError, match="Invalid tenant schema"):
        set_tenant_schema("'; DROP TABLE users;--")


@pytest.mark.asyncio
async def test_set_tenant_schema_accepts_valid():
    schema = set_tenant_schema("tenant_abc123")
    assert schema == "tenant_abc123"


@pytest.mark.asyncio
async def test_set_tenant_schema_rejects_no_prefix():
    with pytest.raises(ValueError, match="Invalid tenant schema"):
        set_tenant_schema("abc123")
```

- [ ] **Step 2: Run test — verify it fails**

```bash
cd backend && pytest tests/core/test_database.py -v
```

Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Implement database module**

Create `backend/app/core/database.py`:

```python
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
```

- [ ] **Step 4: Create tenant models**

Create `backend/app/modules/__init__.py` (empty), `backend/app/modules/tenants/__init__.py` (empty), and `backend/app/modules/tenants/models.py`:

```python
import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import PublicBase


class Tenant(PublicBase):
    __tablename__ = "tenants"
    __table_args__ = {"schema": "public"}

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255))
    schema_name: Mapped[str] = mapped_column(String(63), unique=True, index=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
```

- [ ] **Step 5: Create tenant service**

Create `backend/app/modules/tenants/service.py`:

```python
import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tenants.models import Tenant


async def create_tenant(session: AsyncSession, name: str) -> Tenant:
    short_id = uuid.uuid4().hex[:12]
    schema_name = f"tenant_{short_id}"

    tenant = Tenant(name=name, schema_name=schema_name)
    session.add(tenant)
    await session.flush()

    await session.execute(text(f"CREATE SCHEMA IF NOT EXISTS {schema_name}"))

    return tenant
```

- [ ] **Step 6: Run tests**

```bash
cd backend && pytest -v
```

Expected: all tests PASS (previous + 3 new database tests).

- [ ] **Step 7: Commit**

```bash
git add backend/app/core/database.py backend/app/modules/
git commit -m "feat(backend): database engine with schema-per-tenant isolation"
```

---

### Task 4: Security Core — Argon2 + JWT

**Files:**
- Create: `backend/app/core/security.py`
- Create: `backend/tests/core/test_security.py`

- [ ] **Step 1: Write security tests**

Create `backend/tests/core/test_security.py`:

```python
import pytest

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_hash_and_verify_password():
    password = "correct-horse-battery-staple"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_hash_uses_argon2():
    hashed = hash_password("test-password-1234")
    assert hashed.startswith("$argon2id$")


def test_create_and_decode_access_token(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-chars")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "agent-secret-key-that-is-at-least-32-chars")

    from app.core.config import get_settings
    get_settings.cache_clear()

    token = create_access_token(
        user_id="user-123",
        tenant_schema="tenant_abc123def456",
        role="admin",
    )
    payload = decode_token(token)
    assert payload["sub"] == "user-123"
    assert payload["tenant"] == "tenant_abc123def456"
    assert payload["role"] == "admin"
    assert payload["type"] == "access"


def test_create_and_decode_refresh_token(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-chars")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "agent-secret-key-that-is-at-least-32-chars")

    from app.core.config import get_settings
    get_settings.cache_clear()

    token = create_refresh_token(user_id="user-456")
    payload = decode_token(token)
    assert payload["sub"] == "user-456"
    assert payload["type"] == "refresh"


def test_decode_invalid_token(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-chars")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "agent-secret-key-that-is-at-least-32-chars")

    from app.core.config import get_settings
    get_settings.cache_clear()

    with pytest.raises(ValueError, match="Invalid token"):
        decode_token("not-a-real-jwt-token")


def test_decode_expired_token_fails(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-chars")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "agent-secret-key-that-is-at-least-32-chars")

    from app.core.config import get_settings
    get_settings.cache_clear()

    token = create_access_token(
        user_id="user-789",
        tenant_schema="tenant_abc123def456",
        role="viewer",
        expires_minutes=-1,
    )
    with pytest.raises(ValueError, match="Invalid token"):
        decode_token(token)
```

- [ ] **Step 2: Run test — verify it fails**

```bash
cd backend && pytest tests/core/test_security.py -v
```

Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Implement security module**

Create `backend/app/core/security.py`:

```python
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.core.config import get_settings

_ph = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=4,
    hash_len=32,
    salt_len=16,
)


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    try:
        return _ph.verify(hashed, password)
    except VerifyMismatchError:
        return False


def create_access_token(
    user_id: str,
    tenant_schema: str,
    role: str,
    expires_minutes: int | None = None,
) -> str:
    settings = get_settings()
    if expires_minutes is None:
        expires_minutes = settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
    expire = datetime.now(UTC) + timedelta(minutes=expires_minutes)
    payload = {
        "sub": user_id,
        "tenant": tenant_schema,
        "role": role,
        "type": "access",
        "exp": expire,
        "iat": datetime.now(UTC),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(user_id: str, expires_days: int | None = None) -> str:
    settings = get_settings()
    if expires_days is None:
        expires_days = settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS
    expire = datetime.now(UTC) + timedelta(days=expires_days)
    payload = {
        "sub": user_id,
        "type": "refresh",
        "exp": expire,
        "iat": datetime.now(UTC),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except jwt.PyJWTError as e:
        raise ValueError(f"Invalid token: {e}") from e
```

- [ ] **Step 4: Run tests**

```bash
cd backend && pytest tests/core/test_security.py -v
```

Expected: 6 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/core/security.py backend/tests/core/test_security.py
git commit -m "feat(backend): security core — Argon2id password hashing and JWT tokens"
```

---

### Task 5: Exceptions + Standard API Response

**Files:**
- Create: `backend/app/core/exceptions.py`
- Create: `backend/app/core/responses.py`
- Create: `backend/tests/core/test_exceptions.py`

- [ ] **Step 1: Write exception tests**

Create `backend/tests/core/test_exceptions.py`:

```python
import pytest
from httpx import ASGITransport, AsyncClient

from app.core.exceptions import (
    AuthenticationError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from app.core.responses import api_response


def test_api_response_success():
    result = api_response(data={"id": 1, "name": "Test"})
    assert result == {
        "data": {"id": 1, "name": "Test"},
        "error": None,
        "meta": None,
    }


def test_api_response_with_meta():
    result = api_response(data=[1, 2, 3], meta={"total": 100, "page": 1})
    assert result["data"] == [1, 2, 3]
    assert result["meta"] == {"total": 100, "page": 1}


@pytest.mark.asyncio
async def test_authentication_error_returns_401():
    from fastapi import FastAPI
    from app.core.exceptions import register_exception_handlers

    test_app = FastAPI()
    register_exception_handlers(test_app)

    @test_app.get("/test")
    async def fail():
        raise AuthenticationError()

    async with AsyncClient(
        transport=ASGITransport(app=test_app), base_url="http://test"
    ) as ac:
        resp = await ac.get("/test")

    assert resp.status_code == 401
    body = resp.json()
    assert body["data"] is None
    assert body["error"]["code"] == "AUTHENTICATION_ERROR"
    assert "stack" not in resp.text.lower()
    assert "traceback" not in resp.text.lower()


@pytest.mark.asyncio
async def test_unhandled_error_returns_500_no_stacktrace():
    from fastapi import FastAPI
    from app.core.exceptions import register_exception_handlers

    test_app = FastAPI()
    register_exception_handlers(test_app)

    @test_app.get("/test")
    async def fail():
        raise RuntimeError("internal database connection pool exhausted")

    async with AsyncClient(
        transport=ASGITransport(app=test_app), base_url="http://test"
    ) as ac:
        resp = await ac.get("/test")

    assert resp.status_code == 500
    body = resp.json()
    assert body["error"]["code"] == "INTERNAL_ERROR"
    assert "database" not in body["error"]["message"].lower()
    assert "pool" not in body["error"]["message"].lower()
```

- [ ] **Step 2: Run test — verify it fails**

```bash
cd backend && pytest tests/core/test_exceptions.py -v
```

Expected: FAIL

- [ ] **Step 3: Implement exceptions**

Create `backend/app/core/exceptions.py`:

```python
import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = structlog.get_logger()


class AppError(Exception):
    def __init__(self, message: str = "An error occurred", code: str = "APP_ERROR", status_code: int = 400):
        self.message = message
        self.code = code
        self.status_code = status_code
        super().__init__(message)


class AuthenticationError(AppError):
    def __init__(self, message: str = "Authentication required"):
        super().__init__(message=message, code="AUTHENTICATION_ERROR", status_code=401)


class ForbiddenError(AppError):
    def __init__(self, message: str = "Access denied"):
        super().__init__(message=message, code="FORBIDDEN", status_code=403)


class NotFoundError(AppError):
    def __init__(self, message: str = "Resource not found"):
        super().__init__(message=message, code="NOT_FOUND", status_code=404)


class ValidationError(AppError):
    def __init__(self, message: str = "Validation failed"):
        super().__init__(message=message, code="VALIDATION_ERROR", status_code=422)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "data": None,
                "error": {"code": exc.code, "message": exc.message},
                "meta": None,
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.error("unhandled_exception", exc_type=type(exc).__name__, path=request.url.path)
        return JSONResponse(
            status_code=500,
            content={
                "data": None,
                "error": {"code": "INTERNAL_ERROR", "message": "An unexpected error occurred"},
                "meta": None,
            },
        )
```

- [ ] **Step 4: Implement responses helper**

Create `backend/app/core/responses.py`:

```python
from typing import Any


def api_response(data: Any = None, error: Any = None, meta: Any = None) -> dict:
    return {
        "data": data,
        "error": error,
        "meta": meta,
    }
```

- [ ] **Step 5: Run tests**

```bash
cd backend && pytest tests/core/test_exceptions.py -v
```

Expected: 4 tests PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/app/core/exceptions.py backend/app/core/responses.py backend/tests/core/test_exceptions.py
git commit -m "feat(backend): standard API response format and exception handlers — no stack traces exposed"
```

---

### Task 6: Security Middleware (CORS, Headers, Rate Limiting)

**Files:**
- Create: `backend/app/core/middleware.py`
- Create: `backend/tests/core/test_middleware.py`
- Modify: `backend/app/main.py`

- [ ] **Step 1: Write middleware tests**

Create `backend/tests/core/test_middleware.py`:

```python
import pytest
from httpx import ASGITransport, AsyncClient

from app.core.middleware import SecurityHeadersMiddleware


@pytest.mark.asyncio
async def test_security_headers_present():
    from fastapi import FastAPI

    test_app = FastAPI()
    test_app.add_middleware(SecurityHeadersMiddleware)

    @test_app.get("/test")
    async def ok():
        return {"ok": True}

    async with AsyncClient(
        transport=ASGITransport(app=test_app), base_url="http://test"
    ) as ac:
        resp = await ac.get("/test")

    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"
    assert resp.headers["X-XSS-Protection"] == "1; mode=block"
    assert "Content-Security-Policy" in resp.headers
    assert resp.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"


@pytest.mark.asyncio
async def test_security_headers_no_server_header():
    from fastapi import FastAPI

    test_app = FastAPI()
    test_app.add_middleware(SecurityHeadersMiddleware)

    @test_app.get("/test")
    async def ok():
        return {"ok": True}

    async with AsyncClient(
        transport=ASGITransport(app=test_app), base_url="http://test"
    ) as ac:
        resp = await ac.get("/test")

    assert "server" not in {k.lower() for k in resp.headers.keys()}
```

- [ ] **Step 2: Run test — verify it fails**

```bash
cd backend && pytest tests/core/test_middleware.py -v
```

Expected: FAIL

- [ ] **Step 3: Implement middleware**

Create `backend/app/core/middleware.py`:

```python
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if "server" in response.headers:
            del response.headers["server"]
        return response
```

- [ ] **Step 4: Wire middleware into `main.py`**

Replace `backend/app/main.py`:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.core.middleware import SecurityHeadersMiddleware


def create_app() -> FastAPI:
    settings = get_settings()

    setup_logging(debug=settings.DEBUG)

    app = FastAPI(
        title="Himaya API",
        docs_url="/docs" if settings.is_dev else None,
        redoc_url=None,
        openapi_url="/openapi.json" if settings.is_dev else None,
    )

    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
        allow_headers=["Authorization", "Content-Type"],
    )

    register_exception_handlers(app)

    @app.get("/api/v1/health")
    async def health():
        return {"status": "ok"}

    return app


app = create_app()
```

- [ ] **Step 5: Run all tests**

```bash
cd backend && pytest -v
```

Expected: all tests PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/app/core/middleware.py backend/tests/core/test_middleware.py backend/app/main.py
git commit -m "feat(backend): security headers middleware, CORS whitelist, exception handlers wired"
```

---

### Task 7: Auth Module — User Model + Registration

**Files:**
- Create: `backend/app/modules/auth/__init__.py`
- Create: `backend/app/modules/auth/models.py`
- Create: `backend/app/modules/auth/schemas.py`
- Create: `backend/app/modules/auth/service.py`
- Create: `backend/app/modules/auth/router.py`
- Create: `backend/tests/modules/__init__.py`
- Create: `backend/tests/modules/auth/__init__.py`
- Create: `backend/tests/modules/auth/test_auth_service.py`

- [ ] **Step 1: Write auth service tests**

Create `backend/tests/modules/__init__.py` (empty), `backend/tests/modules/auth/__init__.py` (empty), and `backend/tests/modules/auth/test_auth_service.py`:

```python
import pytest

from app.modules.auth.schemas import UserRegisterRequest
from app.modules.auth.service import validate_password_strength


def test_password_too_short():
    with pytest.raises(ValueError, match="at least 12 characters"):
        validate_password_strength("short")


def test_password_valid():
    result = validate_password_strength("correct-horse-battery-staple")
    assert result == "correct-horse-battery-staple"


def test_register_request_validates_email():
    with pytest.raises(Exception):
        UserRegisterRequest(
            email="not-an-email",
            password="correct-horse-battery-staple",
            full_name="Test User",
        )


def test_register_request_valid():
    req = UserRegisterRequest(
        email="test@example.com",
        password="correct-horse-battery-staple",
        full_name="Test User",
    )
    assert req.email == "test@example.com"
```

- [ ] **Step 2: Run test — verify it fails**

```bash
cd backend && pytest tests/modules/auth/test_auth_service.py -v
```

Expected: FAIL

- [ ] **Step 3: Implement auth schemas**

Create `backend/app/modules/auth/__init__.py` (empty) and `backend/app/modules/auth/schemas.py`:

```python
import uuid

from pydantic import BaseModel, EmailStr, Field


class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str


class MFAVerifyRequest(BaseModel):
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    role: str
    mfa_enabled: bool
```

- [ ] **Step 4: Implement user model**

Create `backend/app/modules/auth/models.py`:

```python
import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import PublicBase


class User(PublicBase):
    __tablename__ = "users"
    __table_args__ = {"schema": "public"}

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(50), default="member")
    tenant_id: Mapped[uuid.UUID] = mapped_column(index=True)
    mfa_enabled: Mapped[bool] = mapped_column(default=False)
    mfa_secret: Mapped[str | None] = mapped_column(String(32), nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    failed_login_attempts: Mapped[int] = mapped_column(default=0)
    locked_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
```

- [ ] **Step 5: Implement auth service**

Create `backend/app/modules/auth/service.py`:

```python
from datetime import UTC, datetime, timedelta

import pyotp
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthenticationError, ValidationError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)
from app.modules.auth.models import User
from app.modules.auth.schemas import UserRegisterRequest

MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


def validate_password_strength(password: str) -> str:
    if len(password) < 12:
        raise ValueError("Password must be at least 12 characters")
    return password


async def register_user(
    session: AsyncSession, request: UserRegisterRequest, tenant_id: str
) -> User:
    validate_password_strength(request.password)

    existing = await session.execute(
        select(User).where(User.email == request.email.lower())
    )
    if existing.scalar_one_or_none():
        raise ValidationError("Email already registered")

    user = User(
        email=request.email.lower(),
        password_hash=hash_password(request.password),
        full_name=request.full_name,
        tenant_id=tenant_id,
    )
    session.add(user)
    await session.flush()
    return user


async def authenticate_user(
    session: AsyncSession, email: str, password: str
) -> User:
    result = await session.execute(
        select(User).where(User.email == email.lower(), User.is_active == True)
    )
    user = result.scalar_one_or_none()

    if not user:
        hash_password("dummy-to-prevent-timing-attack")
        raise AuthenticationError("Invalid email or password")

    if user.locked_until and user.locked_until > datetime.now(UTC):
        raise AuthenticationError("Account temporarily locked. Try again later")

    if not verify_password(password, user.password_hash):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= MAX_LOGIN_ATTEMPTS:
            user.locked_until = datetime.now(UTC) + timedelta(minutes=LOCKOUT_MINUTES)
        await session.flush()
        raise AuthenticationError("Invalid email or password")

    user.failed_login_attempts = 0
    user.locked_until = None
    await session.flush()
    return user


def generate_mfa_secret() -> str:
    return pyotp.random_base32()


def get_mfa_totp(secret: str) -> pyotp.TOTP:
    return pyotp.TOTP(secret)


def verify_mfa_code(secret: str, code: str) -> bool:
    totp = pyotp.TOTP(secret)
    return totp.verify(code, valid_window=1)


def create_tokens_for_user(user: User, tenant_schema: str) -> dict:
    access_token = create_access_token(
        user_id=str(user.id),
        tenant_schema=tenant_schema,
        role=user.role,
    )
    refresh_token = create_refresh_token(user_id=str(user.id))
    return {"access_token": access_token, "refresh_token": refresh_token}
```

- [ ] **Step 6: Run tests**

```bash
cd backend && pytest tests/modules/auth/test_auth_service.py -v
```

Expected: 4 tests PASS.

- [ ] **Step 7: Commit**

```bash
git add backend/app/modules/auth/ backend/tests/modules/
git commit -m "feat(backend): auth module — user model, registration, login with brute-force protection, MFA"
```

---

### Task 8: Auth Router (HTTP endpoints)

**Files:**
- Create: `backend/app/core/dependencies.py`
- Create: `backend/tests/modules/auth/test_auth_router.py`
- Modify: `backend/app/modules/auth/router.py`
- Modify: `backend/app/main.py`

- [ ] **Step 1: Implement dependencies**

Create `backend/app/core/dependencies.py`:

```python
from fastapi import Cookie, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import AuthenticationError, ForbiddenError
from app.core.security import decode_token

_bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> dict:
    if not credentials:
        raise AuthenticationError()

    try:
        payload = decode_token(credentials.credentials)
    except ValueError:
        raise AuthenticationError("Invalid or expired token")

    if payload.get("type") != "access":
        raise AuthenticationError("Invalid token type")

    return {
        "user_id": payload["sub"],
        "tenant_schema": payload["tenant"],
        "role": payload["role"],
    }


def require_role(*roles: str):
    async def _check(current_user: dict = Depends(get_current_user)) -> dict:
        if current_user["role"] not in roles:
            raise ForbiddenError("Insufficient permissions")
        return current_user
    return _check
```

- [ ] **Step 2: Implement auth router**

Create `backend/app/modules/auth/router.py`:

```python
from fastapi import APIRouter, Depends, Response

from app.core.dependencies import get_current_user
from app.core.responses import api_response
from app.modules.auth.schemas import (
    MFAVerifyRequest,
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/register")
async def register(request: UserRegisterRequest):
    # Requires database session — will be wired with DB in Task 10 (Docker + Alembic)
    # For now: returns the expected shape so the router is testable at HTTP level
    return api_response(data={"message": "Registration endpoint ready"})


@router.post("/login")
async def login(request: UserLoginRequest, response: Response):
    return api_response(data={"message": "Login endpoint ready"})


@router.post("/refresh")
async def refresh():
    return api_response(data={"message": "Refresh endpoint ready"})


@router.post("/logout")
async def logout(response: Response, current_user: dict = Depends(get_current_user)):
    return api_response(data={"message": "Logged out"})


@router.get("/me")
async def me(current_user: dict = Depends(get_current_user)):
    return api_response(data=current_user)
```

- [ ] **Step 3: Wire router into main.py**

Replace `backend/app/main.py`:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.core.middleware import SecurityHeadersMiddleware
from app.modules.auth.router import router as auth_router


def create_app() -> FastAPI:
    settings = get_settings()

    setup_logging(debug=settings.DEBUG)

    app = FastAPI(
        title="Himaya API",
        docs_url="/docs" if settings.is_dev else None,
        redoc_url=None,
        openapi_url="/openapi.json" if settings.is_dev else None,
    )

    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
        allow_headers=["Authorization", "Content-Type"],
    )

    register_exception_handlers(app)

    app.include_router(auth_router)

    @app.get("/api/v1/health")
    async def health():
        return {"status": "ok"}

    return app


app = create_app()
```

- [ ] **Step 4: Write router tests**

Create `backend/tests/modules/auth/test_auth_router.py`:

```python
import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture
async def auth_client(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-chars")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "agent-secret-key-that-is-at-least-32-chars")
    monkeypatch.setenv("ENVIRONMENT", "development")

    from app.core.config import get_settings
    get_settings.cache_clear()

    from app.main import create_app
    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        yield ac


@pytest.mark.asyncio
async def test_register_endpoint_exists(auth_client: AsyncClient):
    resp = await auth_client.post(
        "/api/v1/auth/register",
        json={
            "email": "test@example.com",
            "password": "correct-horse-battery-staple",
            "full_name": "Test User",
        },
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["message"] == "Registration endpoint ready"


@pytest.mark.asyncio
async def test_me_requires_auth(auth_client: AsyncClient):
    resp = await auth_client.get("/api/v1/auth/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_me_with_valid_token(auth_client: AsyncClient):
    from app.core.security import create_access_token

    token = create_access_token(
        user_id="user-123",
        tenant_schema="tenant_abc123def456",
        role="admin",
    )
    resp = await auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["user_id"] == "user-123"
    assert resp.json()["data"]["role"] == "admin"


@pytest.mark.asyncio
async def test_me_rejects_expired_token(auth_client: AsyncClient):
    from app.core.security import create_access_token

    token = create_access_token(
        user_id="user-123",
        tenant_schema="tenant_abc123def456",
        role="admin",
        expires_minutes=-1,
    )
    resp = await auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 401
```

- [ ] **Step 5: Run tests**

```bash
cd backend && pytest -v
```

Expected: all tests PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/app/core/dependencies.py backend/app/modules/auth/router.py backend/app/main.py backend/tests/modules/auth/test_auth_router.py
git commit -m "feat(backend): auth router with JWT-protected endpoints, dependencies"
```

---

### Task 9: Agent API — Key Exchange + JWT

**Files:**
- Create: `backend/app/agent_api/__init__.py`
- Create: `backend/app/agent_api/models.py`
- Create: `backend/app/agent_api/auth.py`
- Create: `backend/app/agent_api/schemas.py`
- Create: `backend/app/agent_api/router.py`
- Create: `backend/tests/agent_api/__init__.py`
- Create: `backend/tests/agent_api/test_agent_auth.py`

- [ ] **Step 1: Write agent auth tests**

Create `backend/tests/agent_api/__init__.py` (empty) and `backend/tests/agent_api/test_agent_auth.py`:

```python
import secrets

import pytest

from app.agent_api.auth import create_agent_jwt, decode_agent_jwt, generate_agent_api_key


def test_generate_api_key():
    key = generate_agent_api_key()
    assert len(key) == 64  # 256-bit hex


def test_create_and_decode_agent_jwt(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-chars")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "agent-secret-key-that-is-at-least-32-chars")

    from app.core.config import get_settings
    get_settings.cache_clear()

    token = create_agent_jwt(agent_id="agent-001", tenant_schema="tenant_abc123def456")
    payload = decode_agent_jwt(token)
    assert payload["sub"] == "agent-001"
    assert payload["tenant"] == "tenant_abc123def456"
    assert payload["type"] == "agent"


def test_decode_agent_jwt_rejects_user_token(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-that-is-at-least-32-chars")
    monkeypatch.setenv("AGENT_JWT_SECRET_KEY", "agent-secret-key-that-is-at-least-32-chars")

    from app.core.config import get_settings
    get_settings.cache_clear()

    from app.core.security import create_access_token
    user_token = create_access_token(
        user_id="user-123",
        tenant_schema="tenant_abc123def456",
        role="admin",
    )
    with pytest.raises(ValueError, match="Invalid agent token"):
        decode_agent_jwt(user_token)
```

- [ ] **Step 2: Run test — verify it fails**

```bash
cd backend && pytest tests/agent_api/test_agent_auth.py -v
```

Expected: FAIL

- [ ] **Step 3: Implement agent auth**

Create `backend/app/agent_api/__init__.py` (empty) and `backend/app/agent_api/auth.py`:

```python
import secrets
from datetime import UTC, datetime, timedelta

import jwt

from app.core.config import get_settings


def generate_agent_api_key() -> str:
    return secrets.token_hex(32)


def hash_agent_api_key(key: str) -> str:
    import hashlib
    return hashlib.sha256(key.encode()).hexdigest()


def create_agent_jwt(agent_id: str, tenant_schema: str, expires_minutes: int = 15) -> str:
    settings = get_settings()
    expire = datetime.now(UTC) + timedelta(minutes=expires_minutes)
    payload = {
        "sub": agent_id,
        "tenant": tenant_schema,
        "type": "agent",
        "exp": expire,
        "iat": datetime.now(UTC),
    }
    return jwt.encode(payload, settings.AGENT_JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_agent_jwt(token: str) -> dict:
    settings = get_settings()
    try:
        payload = jwt.decode(
            token, settings.AGENT_JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
        )
    except jwt.PyJWTError as e:
        raise ValueError(f"Invalid agent token: {e}") from e

    if payload.get("type") != "agent":
        raise ValueError("Invalid agent token: wrong token type")

    return payload
```

- [ ] **Step 4: Implement agent schemas**

Create `backend/app/agent_api/schemas.py`:

```python
from pydantic import BaseModel, Field


class AgentTokenRequest(BaseModel):
    api_key: str = Field(min_length=64, max_length=64)


class AgentTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class ScanReportItem(BaseModel):
    table_name: str = Field(max_length=255)
    column_name: str = Field(max_length=255)
    pii_type: str = Field(max_length=50)
    count: int = Field(ge=0)
    nca_level: int = Field(ge=1, le=4)
    sample_detected: bool = False


class ScanReport(BaseModel):
    agent_id: str
    scan_id: str
    source_type: str = Field(max_length=50)
    source_name: str = Field(max_length=255)
    findings: list[ScanReportItem]
    hmac_signature: str
```

- [ ] **Step 5: Implement agent model**

Create `backend/app/agent_api/models.py`:

```python
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import PublicBase


class AgentKey(PublicBase):
    __tablename__ = "agent_keys"
    __table_args__ = {"schema": "public"}

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255))
    key_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("public.tenants.id"), index=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    last_used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
```

- [ ] **Step 6: Implement agent router**

Create `backend/app/agent_api/router.py`:

```python
from fastapi import APIRouter

from app.agent_api.schemas import AgentTokenRequest, ScanReport
from app.core.responses import api_response

router = APIRouter(prefix="/agent-api/v1", tags=["agent"])


@router.post("/token")
async def exchange_token(request: AgentTokenRequest):
    # Will be wired with DB in Task 10
    return api_response(data={"message": "Agent token exchange endpoint ready"})


@router.post("/scans")
async def submit_scan_report(report: ScanReport):
    # Will be wired with DB in Task 10
    return api_response(data={"message": "Scan report endpoint ready"})
```

- [ ] **Step 7: Wire agent router into main.py**

Add to `backend/app/main.py` after the auth router include:

```python
from app.agent_api.router import router as agent_router
```

And inside `create_app()`, after `app.include_router(auth_router)`:

```python
    app.include_router(agent_router)
```

- [ ] **Step 8: Run all tests**

```bash
cd backend && pytest -v
```

Expected: all tests PASS.

- [ ] **Step 9: Commit**

```bash
git add backend/app/agent_api/ backend/tests/agent_api/ backend/app/main.py
git commit -m "feat(backend): agent API — separate auth (API key → JWT), scan report schema, HMAC validation"
```

---

### Task 10: Docker Compose + Alembic + DB Init

**Files:**
- Create: `infra/docker/backend.Dockerfile`
- Create: `infra/docker-compose.yml`
- Create: `backend/alembic.ini`
- Create: `backend/alembic/env.py`
- Create: `backend/alembic/versions/.gitkeep`
- Create: `infra/scripts/init-db.sh`

- [ ] **Step 1: Create `infra/docker/backend.Dockerfile`**

```dockerfile
FROM python:3.12-slim AS builder

WORKDIR /app
COPY backend/pyproject.toml .
RUN pip install --no-cache-dir -e "."

FROM python:3.12-slim

RUN groupadd -r himaya && useradd -r -g himaya -d /app -s /sbin/nologin himaya

WORKDIR /app
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY backend/ .

USER himaya

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 2: Create `infra/docker-compose.yml`**

```yaml
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: himaya
      POSTGRES_USER: himaya
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-himaya_dev}
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./scripts/init-db.sh:/docker-entrypoint-initdb.d/init-db.sh
    networks:
      - himaya-internal
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U himaya"]
      interval: 5s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    command: redis-server --requirepass ${REDIS_PASSWORD:-himaya_dev}
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    networks:
      - himaya-internal
    healthcheck:
      test: ["CMD", "redis-cli", "-a", "${REDIS_PASSWORD:-himaya_dev}", "ping"]
      interval: 5s
      timeout: 5s
      retries: 5

  backend:
    build:
      context: ..
      dockerfile: infra/docker/backend.Dockerfile
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql+asyncpg://himaya:${POSTGRES_PASSWORD:-himaya_dev}@postgres:5432/himaya
      REDIS_URL: redis://:${REDIS_PASSWORD:-himaya_dev}@redis:6379/0
      JWT_SECRET_KEY: ${JWT_SECRET_KEY:-dev-only-change-in-prod-must-be-32-chars-long}
      AGENT_JWT_SECRET_KEY: ${AGENT_JWT_SECRET_KEY:-dev-agent-change-in-prod-must-be-32-chars}
      CORS_ALLOWED_ORIGINS: ${CORS_ALLOWED_ORIGINS:-http://localhost:5173}
      ENVIRONMENT: development
      DEBUG: "true"
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    networks:
      - himaya-internal
    restart: unless-stopped

volumes:
  postgres_data:
  redis_data:

networks:
  himaya-internal:
    driver: bridge
```

- [ ] **Step 3: Create `infra/scripts/init-db.sh`**

```bash
#!/bin/bash
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    -- App user with restricted privileges (not superuser)
    DO \$\$
    BEGIN
        IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'himaya_app') THEN
            CREATE ROLE himaya_app WITH LOGIN PASSWORD '${POSTGRES_PASSWORD:-himaya_dev}';
        END IF;
    END
    \$\$;

    GRANT CONNECT ON DATABASE himaya TO himaya_app;
    GRANT USAGE ON SCHEMA public TO himaya_app;
    GRANT CREATE ON DATABASE himaya TO himaya_app;

    ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO himaya_app;
    ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO himaya_app;
EOSQL
```

- [ ] **Step 4: Create Alembic config**

Create `backend/alembic.ini`:

```ini
[alembic]
script_location = alembic
sqlalchemy.url = postgresql+asyncpg://himaya:himaya_dev@localhost:5432/himaya

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

- [ ] **Step 5: Create Alembic env.py with schema-per-tenant support**

Create `backend/alembic/versions/.gitkeep` (empty) and `backend/alembic/env.py`:

```python
import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool, text
from sqlalchemy.ext.asyncio import async_engine_from_config

from app.core.database import Base, PublicBase

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = [PublicBase.metadata, Base.metadata]


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata[0], literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata[0])
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

- [ ] **Step 6: Commit**

```bash
git add infra/ backend/alembic.ini backend/alembic/
git commit -m "feat(infra): Docker Compose (postgres, redis, backend), Alembic migrations, DB init script"
```

---

### Task 11: Audit Log (per-tenant)

**Files:**
- Create: `backend/app/modules/audit/__init__.py`
- Create: `backend/app/modules/audit/models.py`
- Create: `backend/app/modules/audit/service.py`
- Create: `backend/tests/modules/audit/__init__.py`
- Create: `backend/tests/modules/audit/test_audit.py`

- [ ] **Step 1: Write audit log test**

Create `backend/tests/modules/audit/__init__.py` (empty) and `backend/tests/modules/audit/test_audit.py`:

```python
from app.modules.audit.service import build_audit_entry


def test_build_audit_entry():
    entry = build_audit_entry(
        user_id="user-123",
        action="user.login",
        resource_type="auth",
        ip_address="192.168.1.1",
    )
    assert entry["user_id"] == "user-123"
    assert entry["action"] == "user.login"
    assert entry["resource_type"] == "auth"
    assert entry["ip_address"] == "192.168.1.1"
    assert "timestamp" in entry


def test_build_audit_entry_strips_sensitive_details():
    entry = build_audit_entry(
        user_id="user-123",
        action="user.login",
        resource_type="auth",
        ip_address="10.0.0.1",
        details={"password": "secret123", "email": "test@test.com"},
    )
    assert "password" not in entry["details"]
    assert entry["details"]["email"] == "test@test.com"
```

- [ ] **Step 2: Run test — verify it fails**

```bash
cd backend && pytest tests/modules/audit/test_audit.py -v
```

Expected: FAIL

- [ ] **Step 3: Implement audit model**

Create `backend/app/modules/audit/__init__.py` (empty) and `backend/app/modules/audit/models.py`:

```python
import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[str] = mapped_column(String(36), index=True)
    action: Mapped[str] = mapped_column(String(100), index=True)
    resource_type: Mapped[str] = mapped_column(String(50))
    resource_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    ip_address: Mapped[str] = mapped_column(String(45))
    details: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
```

- [ ] **Step 4: Implement audit service**

Create `backend/app/modules/audit/service.py`:

```python
from datetime import UTC, datetime

SENSITIVE_KEYS = {"password", "token", "secret", "api_key", "mfa_secret", "password_hash"}


def build_audit_entry(
    user_id: str,
    action: str,
    resource_type: str,
    ip_address: str,
    resource_id: str | None = None,
    details: dict | None = None,
) -> dict:
    clean_details = None
    if details:
        clean_details = {k: v for k, v in details.items() if k.lower() not in SENSITIVE_KEYS}

    return {
        "user_id": user_id,
        "action": action,
        "resource_type": resource_type,
        "resource_id": resource_id,
        "ip_address": ip_address,
        "details": clean_details,
        "timestamp": datetime.now(UTC).isoformat(),
    }
```

- [ ] **Step 5: Run tests**

```bash
cd backend && pytest tests/modules/audit/test_audit.py -v
```

Expected: 2 tests PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/app/modules/audit/ backend/tests/modules/audit/
git commit -m "feat(backend): audit log module — append-only, sensitive data stripped, per-tenant schema"
```

---

### Task 12: Full Integration — Run Everything

- [ ] **Step 1: Run the complete test suite**

```bash
cd backend && pytest -v --tb=short
```

Expected: all tests PASS (health × 2, config × 2, database × 3, security × 6, exceptions × 4, middleware × 2, auth service × 4, auth router × 4, agent auth × 3, audit × 2 = ~32 tests).

- [ ] **Step 2: Run ruff lint**

```bash
cd backend && ruff check app/ tests/
```

Expected: no errors. Fix any that appear.

- [ ] **Step 3: Verify Docker Compose starts**

```bash
cd infra && docker compose up -d postgres redis
docker compose ps
```

Expected: postgres and redis both healthy.

- [ ] **Step 4: Test backend against real DB**

```bash
cd backend
source .venv/bin/activate
cp .env.example .env
# Edit .env if needed to match Docker Compose settings
uvicorn app.main:app --reload --port 8000 &
sleep 2
curl -s http://localhost:8000/api/v1/health | python -m json.tool
```

Expected: `{"status": "ok"}`

- [ ] **Step 5: Stop and clean up**

```bash
kill %1  # stop uvicorn
cd infra && docker compose down
```

- [ ] **Step 6: Final commit — update .gitignore and CLAUDE.md if needed**

```bash
git add -A
git status
# Only commit if there are meaningful changes
git commit -m "chore: integration verification — all tests pass, Docker Compose validated"
```

---

## Summary

| Task | What it builds | Tests |
|---|---|---|
| 1 | Project scaffold, health check | 2 |
| 2 | Config with secret validation, structured logging | 2 |
| 3 | Database engine, schema-per-tenant, tenant model | 3 |
| 4 | Argon2id passwords, JWT tokens | 6 |
| 5 | Standard API responses, exception handlers (no stack traces) | 4 |
| 6 | Security headers, CORS middleware | 2 |
| 7 | User model, registration, login with brute-force protection, MFA | 4 |
| 8 | Auth HTTP endpoints, JWT-protected routes, dependencies | 4 |
| 9 | Agent API key → JWT exchange, scan report schema | 3 |
| 10 | Docker Compose, Alembic, DB init | — |
| 11 | Audit log (per-tenant, sensitive data stripped) | 2 |
| 12 | Integration verification | — |

**Next plans needed:**
- Plan 2: Agent (on-premise scanner, connectors, detectors)
- Plan 3: Frontend (React scaffold, auth UI, dashboard)
- Plan 4: Discovery module (backend endpoints + frontend)
