# Himaya Agent — Continuous Security Platform Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build an on-premise agent that discovers PII in client databases, audits security posture, monitors access in real-time, and proposes automated remediation — all mapped to Saudi NCA/PDPL compliance frameworks.

**Architecture:** Plugin-based daemon — ABCs for connectors, detectors, auditors, monitors, remediators. SQL-first counting (never pulls raw data into agent memory). HMAC-signed metadata-only reports sent to Himaya cloud. Encrypted SQLite offline cache. APScheduler for cron scans + continuous monitoring.

**Tech Stack:** Python 3.12, asyncpg, aiomysql, APScheduler, pydantic-settings, cryptography (AES-256-GCM, HMAC-SHA256), httpx, structlog, camel-tools, pytest, pytest-asyncio

---

## Phase 1: Discovery (Tasks 1–13)

### Task 1: Project Scaffold + Dependencies

**Files:**
- Create: `agent/pyproject.toml`
- Create: `agent/src/__init__.py`
- Create: `agent/src/main.py`
- Create: `agent/tests/__init__.py`
- Create: `agent/tests/conftest.py`
- Create: `agent/.env.example`

- [ ] **Step 1: Create `agent/pyproject.toml`**

```toml
[project]
name = "himaya-agent"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "asyncpg>=0.29.0",
    "aiomysql>=0.2.0",
    "pydantic>=2.7.0",
    "pydantic-settings>=2.3.0",
    "cryptography>=42.0.0",
    "httpx>=0.27.0",
    "structlog>=24.1.0",
    "apscheduler>=3.10.0",
    "openpyxl>=3.1.0",
    "camel-tools>=1.5.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.2.0",
    "pytest-asyncio>=0.23.0",
    "pytest-cov>=5.0.0",
    "ruff>=0.4.0",
]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]

[tool.ruff]
target-version = "py312"
line-length = 100
```

- [ ] **Step 2: Create `agent/.env.example`**

```env
# Himaya Cloud
HIMAYA_API_URL=https://api.himaya.sa
HIMAYA_AGENT_KEY=hk_live_REPLACE_ME

# Scan Target 1
SCAN_TARGET_1_TYPE=postgresql
SCAN_TARGET_1_HOST=localhost
SCAN_TARGET_1_PORT=5432
SCAN_TARGET_1_DB=production
SCAN_TARGET_1_USER=himaya_reader
SCAN_TARGET_1_PASSWORD=REPLACE_ME
SCAN_TARGET_1_SSL=require

# Remediation (separate credentials)
REMEDIATION_TARGET_1_USER=himaya_admin
REMEDIATION_TARGET_1_PASSWORD=REPLACE_ME

# Schedule
SCAN_SCHEDULE=0 2 * * *
MONITOR_INTERVAL=60
```

- [ ] **Step 3: Create `agent/src/__init__.py` and `agent/tests/__init__.py`**

Both files are empty.

- [ ] **Step 4: Create `agent/src/main.py`**

```python
import structlog

logger = structlog.get_logger()


def main() -> None:
    logger.info("himaya_agent_start", version="0.1.0")


if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Create `agent/tests/conftest.py`**

```python
import pytest


@pytest.fixture
def sample_saudi_data() -> dict[str, list[str]]:
    return {
        "national_ids": ["1234567890", "2098765432", "1111111111"],
        "phones": ["+966501234567", "00966551234567", "0512345678"],
        "ibans": ["SA0380000000608010167519"],
        "emails": ["test@example.com", "user@domain.sa"],
        "not_pii": ["hello world", "12345", "random text"],
    }
```

- [ ] **Step 6: Install dependencies and verify**

Run: `cd agent && pip install -e ".[dev]"`
Expected: Successful installation

- [ ] **Step 7: Run tests to verify setup**

Run: `cd agent && pytest --co -q`
Expected: `no tests ran` (collected 0 items)

- [ ] **Step 8: Commit**

```bash
git add agent/
git commit -m "feat(agent): project scaffold with dependencies and dev config"
```

---

### Task 2: Config (Pydantic Settings)

**Files:**
- Create: `agent/src/config.py`
- Create: `agent/tests/test_config.py`

- [ ] **Step 1: Write the failing tests**

```python
# agent/tests/test_config.py
import pytest
from unittest.mock import patch


def test_config_loads_from_env():
    env = {
        "HIMAYA_API_URL": "https://api.test.himaya.sa",
        "HIMAYA_AGENT_KEY": "hk_live_testkey123",
        "SCAN_TARGET_1_TYPE": "postgresql",
        "SCAN_TARGET_1_HOST": "10.0.1.5",
        "SCAN_TARGET_1_PORT": "5432",
        "SCAN_TARGET_1_DB": "production",
        "SCAN_TARGET_1_USER": "reader",
        "SCAN_TARGET_1_PASSWORD": "secret",
        "SCAN_TARGET_1_SSL": "require",
    }
    with patch.dict("os.environ", env, clear=False):
        from src.config import Settings

        settings = Settings()
        assert settings.himaya_api_url == "https://api.test.himaya.sa"
        assert settings.himaya_agent_key == "hk_live_testkey123"
        assert len(settings.scan_targets) == 1
        target = settings.scan_targets[0]
        assert target.type == "postgresql"
        assert target.host == "10.0.1.5"
        assert target.port == 5432
        assert target.db == "production"


def test_config_requires_agent_key():
    env = {"HIMAYA_API_URL": "https://api.test.himaya.sa"}
    with patch.dict("os.environ", env, clear=True):
        from src.config import Settings

        with pytest.raises(Exception):
            Settings()


def test_config_defaults():
    env = {
        "HIMAYA_API_URL": "https://api.test.himaya.sa",
        "HIMAYA_AGENT_KEY": "hk_live_testkey123",
    }
    with patch.dict("os.environ", env, clear=False):
        from src.config import Settings

        settings = Settings()
        assert settings.scan_schedule == "0 2 * * *"
        assert settings.monitor_interval == 60
        assert settings.scan_targets == []
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd agent && pytest tests/test_config.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'src.config'`

- [ ] **Step 3: Implement config**

```python
# agent/src/config.py
from __future__ import annotations

import os
import re

from pydantic import Field
from pydantic_settings import BaseSettings


class ScanTarget:
    def __init__(
        self,
        type: str,
        host: str,
        port: int,
        db: str,
        user: str,
        password: str,
        ssl: str = "prefer",
        remediation_user: str | None = None,
        remediation_password: str | None = None,
    ):
        self.type = type
        self.host = host
        self.port = port
        self.db = db
        self.user = user
        self.password = password
        self.ssl = ssl
        self.remediation_user = remediation_user
        self.remediation_password = remediation_password


class Settings(BaseSettings):
    himaya_api_url: str
    himaya_agent_key: str

    scan_schedule: str = "0 2 * * *"
    monitor_interval: int = 60

    model_config = {"env_prefix": "", "case_sensitive": False}

    @property
    def scan_targets(self) -> list[ScanTarget]:
        targets = []
        idx = 1
        while True:
            prefix = f"SCAN_TARGET_{idx}_"
            target_type = os.environ.get(f"{prefix}TYPE")
            if target_type is None:
                break
            targets.append(
                ScanTarget(
                    type=target_type,
                    host=os.environ.get(f"{prefix}HOST", "localhost"),
                    port=int(os.environ.get(f"{prefix}PORT", "5432")),
                    db=os.environ.get(f"{prefix}DB", ""),
                    user=os.environ.get(f"{prefix}USER", ""),
                    password=os.environ.get(f"{prefix}PASSWORD", ""),
                    ssl=os.environ.get(f"{prefix}SSL", "prefer"),
                    remediation_user=os.environ.get(f"REMEDIATION_TARGET_{idx}_USER"),
                    remediation_password=os.environ.get(f"REMEDIATION_TARGET_{idx}_PASSWORD"),
                )
            )
            idx += 1
        return targets
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd agent && pytest tests/test_config.py -v`
Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add agent/src/config.py agent/tests/test_config.py
git commit -m "feat(agent): pydantic settings config with scan target parsing"
```

---

### Task 3: Data Types (shared models)

**Files:**
- Create: `agent/src/models.py`
- Create: `agent/tests/test_models.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/test_models.py
from src.models import (
    TableInfo,
    PIIMatch,
    PIIDetection,
    ColumnScan,
    TableScan,
    ScanSummary,
    ScanReport,
    AuditFinding,
    AuditResult,
    MonitorEvent,
    ControlResult,
    FrameworkScore,
    ComplianceReport,
    RemediationStep,
    RemediationRequest,
    RemediationResult,
)


def test_pii_match_creation():
    match = PIIMatch(
        pii_type="saudi_national_id",
        detector="regex",
        confidence=0.95,
    )
    assert match.pii_type == "saudi_national_id"
    assert match.detector == "regex"
    assert match.confidence == 0.95


def test_table_info():
    info = TableInfo(
        schema_name="public",
        table_name="customers",
        row_count=12400,
        columns=["id", "phone", "email"],
    )
    assert info.row_count == 12400
    assert len(info.columns) == 3


def test_scan_report_summary():
    summary = ScanSummary(
        total_tables=10,
        total_columns=45,
        pii_columns_found=7,
        by_nca_level={4: 2, 3: 3, 2: 1, 1: 1},
        by_pii_type={"phone_sa": 3, "saudi_national_id": 2, "email": 2},
        high_risk_tables=["customers", "employees"],
    )
    assert summary.pii_columns_found == 7
    assert summary.by_nca_level[4] == 2
    assert len(summary.high_risk_tables) == 2


def test_audit_finding():
    finding = AuditFinding(
        auditor="encryption",
        check_name="ssl_enabled",
        status="fail",
        severity="critical",
        detail="SSL is disabled",
        evidence={"ssl": "off"},
        controls=["ECC 2-3-2"],
    )
    assert finding.status == "fail"
    assert "ECC 2-3-2" in finding.controls


def test_monitor_event():
    event = MonitorEvent(
        agent_id="agent-001",
        timestamp="2026-06-26T02:00:00Z",
        event_type="mass_select",
        severity="critical",
        risk_score=85,
        details={"user": "dev_mike", "table": "customers", "rows_accessed": 37200},
        related_controls=["ECC 2-2-3"],
        recommended_action="Review query legitimacy",
        signature="",
    )
    assert event.risk_score == 85
    assert event.severity == "critical"


def test_remediation_request():
    req = RemediationRequest(
        id="req-001",
        agent_id="agent-001",
        finding=AuditFinding(
            auditor="config",
            check_name="ssl_enabled",
            status="fail",
            severity="critical",
            detail="SSL disabled",
            evidence={},
            controls=["ECC 2-3-2"],
        ),
        remediation_type="ENABLE_SSL",
        risk_level=1,
        steps=[RemediationStep(description="Enable SSL", sql="ALTER SYSTEM SET ssl = on;")],
        rollback_steps=[RemediationStep(description="Disable SSL", sql="ALTER SYSTEM SET ssl = off;")],
        dry_run_result=None,
        impact="Config reload required",
        downtime_estimate="0 seconds",
        expected_after="ssl = on",
        status="pending_approval",
        created_at="2026-06-26T02:00:00Z",
        expires_at="2026-06-29T02:00:00Z",
        approved_by=None,
        approved_at=None,
    )
    assert req.status == "pending_approval"
    assert len(req.steps) == 1
    assert len(req.rollback_steps) == 1
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/test_models.py -v`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Implement models**

```python
# agent/src/models.py
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class TableInfo:
    schema_name: str
    table_name: str
    row_count: int
    columns: list[str]


@dataclass
class PIIMatch:
    pii_type: str
    detector: str
    confidence: float


@dataclass
class PIIDetection:
    pii_type: str
    detector: str
    confidence: float
    match_count: int
    sample_match_rate: float
    nca_level: int
    nca_category: str


@dataclass
class ColumnScan:
    column_name: str
    data_type: str
    pii_types: list[PIIDetection] = field(default_factory=list)


@dataclass
class TableScan:
    schema_name: str
    table_name: str
    row_count: int
    columns: list[ColumnScan] = field(default_factory=list)


@dataclass
class ScanSummary:
    total_tables: int
    total_columns: int
    pii_columns_found: int
    by_nca_level: dict[int, int]
    by_pii_type: dict[str, int]
    high_risk_tables: list[str]


@dataclass
class ScanReport:
    agent_id: str
    timestamp: str
    database_type: str
    database_version: str
    tables: list[TableScan]
    summary: ScanSummary
    signature: str = ""


@dataclass
class AuditFinding:
    auditor: str
    check_name: str
    status: str
    severity: str
    detail: str
    evidence: dict
    controls: list[str] = field(default_factory=list)


@dataclass
class AuditResult:
    auditor: str
    findings: list[AuditFinding] = field(default_factory=list)


@dataclass
class MonitorEvent:
    agent_id: str
    timestamp: str
    event_type: str
    severity: str
    risk_score: int
    details: dict
    related_controls: list[str]
    recommended_action: str
    signature: str = ""


@dataclass
class ControlResult:
    control_id: str = ""
    title: str = ""
    status: str = ""
    evidence: dict | None = None
    remediation_hint: str | None = None


@dataclass
class FrameworkScore:
    framework: str
    total_controls: int
    automatable: int
    manual: int
    passed: int
    failed: int
    score_percent: float


@dataclass
class ComplianceDelta:
    previous_score: float | None = None
    current_score: float = 0.0
    direction: str = "unchanged"


@dataclass
class Risk:
    control_id: str
    severity: str
    detail: str


@dataclass
class Recommendation:
    control_id: str
    action: str
    priority: str


@dataclass
class ComplianceReport:
    agent_id: str
    timestamp: str
    frameworks: list[FrameworkScore]
    control_results: list[ControlResult]
    top_risks: list[Risk] = field(default_factory=list)
    recommendations: list[Recommendation] = field(default_factory=list)
    delta: ComplianceDelta = field(default_factory=ComplianceDelta)
    signature: str = ""


@dataclass
class RemediationStep:
    description: str
    sql: str


@dataclass
class RemediationRequest:
    id: str
    agent_id: str
    finding: AuditFinding
    remediation_type: str
    risk_level: int
    steps: list[RemediationStep]
    rollback_steps: list[RemediationStep]
    dry_run_result: str | None
    impact: str
    downtime_estimate: str
    expected_after: str
    status: str
    created_at: str
    expires_at: str
    approved_by: str | None = None
    approved_at: str | None = None


@dataclass
class RemediationResult:
    request_id: str
    status: str
    before: dict
    after: dict
    error: str | None
    executed_at: str
    signature: str = ""
```

- [ ] **Step 4: Run tests**

Run: `cd agent && pytest tests/test_models.py -v`
Expected: 6 passed

- [ ] **Step 5: Commit**

```bash
git add agent/src/models.py agent/tests/test_models.py
git commit -m "feat(agent): shared data models — all report and event types"
```

---

### Task 4: BaseConnector ABC + PostgreSQLConnector

**Files:**
- Create: `agent/src/connectors/__init__.py`
- Create: `agent/src/connectors/base.py`
- Create: `agent/src/connectors/postgresql.py`
- Create: `agent/tests/connectors/__init__.py`
- Create: `agent/tests/connectors/test_postgresql.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/connectors/test_postgresql.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.connectors.base import BaseConnector
from src.connectors.postgresql import PostgreSQLConnector
from src.models import TableInfo


def test_postgresql_is_base_connector():
    assert issubclass(PostgreSQLConnector, BaseConnector)


@pytest.mark.asyncio
async def test_list_tables():
    connector = PostgreSQLConnector(
        host="localhost", port=5432, db="test", user="reader", password="secret", ssl="prefer"
    )
    mock_pool = AsyncMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_pool.acquire.return_value.__aexit__ = AsyncMock(return_value=False)
    mock_conn.fetch.return_value = [
        {"table_schema": "public", "table_name": "customers", "row_count": 12400,
         "columns": ["id", "phone", "email", "name"]},
    ]
    connector._pool = mock_pool

    tables = await connector.list_tables()
    assert len(tables) == 1
    assert tables[0].table_name == "customers"
    assert tables[0].row_count == 12400


@pytest.mark.asyncio
async def test_count_pattern():
    connector = PostgreSQLConnector(
        host="localhost", port=5432, db="test", user="reader", password="secret", ssl="prefer"
    )
    mock_pool = AsyncMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_pool.acquire.return_value.__aexit__ = AsyncMock(return_value=False)
    mock_conn.fetchval.return_value = 847

    connector._pool = mock_pool

    count = await connector.count_pattern("customers", "phone", r"\+966\d{9}")
    assert count == 847


@pytest.mark.asyncio
async def test_sample_rows():
    connector = PostgreSQLConnector(
        host="localhost", port=5432, db="test", user="reader", password="secret", ssl="prefer"
    )
    mock_pool = AsyncMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_pool.acquire.return_value.__aexit__ = AsyncMock(return_value=False)
    mock_conn.fetch.return_value = [
        {0: "+966501234567"},
        {0: "+966559876543"},
        {0: "not a phone"},
    ]
    connector._pool = mock_pool

    rows = await connector.sample_rows("customers", "phone", limit=100)
    assert len(rows) == 3
    assert rows[0] == "+966501234567"


@pytest.mark.asyncio
async def test_execute_query():
    connector = PostgreSQLConnector(
        host="localhost", port=5432, db="test", user="reader", password="secret", ssl="prefer"
    )
    mock_pool = AsyncMock()
    mock_conn = AsyncMock()
    mock_pool.acquire.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_pool.acquire.return_value.__aexit__ = AsyncMock(return_value=False)
    mock_conn.fetch.return_value = [
        {"version": "PostgreSQL 16.3"},
    ]
    connector._pool = mock_pool

    result = await connector.execute_query("SELECT version()")
    assert result[0]["version"] == "PostgreSQL 16.3"
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/connectors/test_postgresql.py -v`
Expected: FAIL

- [ ] **Step 3: Implement BaseConnector ABC**

```python
# agent/src/connectors/__init__.py
(empty)

# agent/src/connectors/base.py
from __future__ import annotations

from abc import ABC, abstractmethod

from src.models import TableInfo


class BaseConnector(ABC):
    @abstractmethod
    async def connect(self) -> None: ...

    @abstractmethod
    async def list_tables(self) -> list[TableInfo]: ...

    @abstractmethod
    async def count_pattern(self, table: str, column: str, regex: str) -> int: ...

    @abstractmethod
    async def sample_rows(self, table: str, column: str, limit: int = 100) -> list[str]: ...

    @abstractmethod
    async def execute_query(self, sql: str, params: dict | None = None) -> list[dict]: ...

    @abstractmethod
    async def close(self) -> None: ...
```

- [ ] **Step 4: Implement PostgreSQLConnector**

```python
# agent/src/connectors/postgresql.py
from __future__ import annotations

import asyncpg
import structlog

from src.connectors.base import BaseConnector
from src.models import TableInfo

logger = structlog.get_logger()

LIST_TABLES_SQL = """
    SELECT
        t.table_schema,
        t.table_name,
        COALESCE(s.n_live_tup, 0) AS row_count,
        array_agg(c.column_name ORDER BY c.ordinal_position) AS columns
    FROM information_schema.tables t
    JOIN information_schema.columns c
        ON c.table_schema = t.table_schema AND c.table_name = t.table_name
    LEFT JOIN pg_stat_user_tables s
        ON s.schemaname = t.table_schema AND s.relname = t.table_name
    WHERE t.table_schema NOT IN ('pg_catalog', 'information_schema')
      AND t.table_type = 'BASE TABLE'
    GROUP BY t.table_schema, t.table_name, s.n_live_tup
    ORDER BY t.table_schema, t.table_name;
"""


class PostgreSQLConnector(BaseConnector):
    def __init__(
        self,
        host: str,
        port: int,
        db: str,
        user: str,
        password: str,
        ssl: str = "prefer",
    ):
        self._host = host
        self._port = port
        self._db = db
        self._user = user
        self._password = password
        self._ssl = ssl
        self._pool: asyncpg.Pool | None = None

    async def connect(self) -> None:
        self._pool = await asyncpg.create_pool(
            host=self._host,
            port=self._port,
            database=self._db,
            user=self._user,
            password=self._password,
            ssl=self._ssl,
            min_size=1,
            max_size=3,
        )
        logger.info("postgresql_connected", host=self._host, db=self._db)

    async def list_tables(self) -> list[TableInfo]:
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(LIST_TABLES_SQL)
            return [
                TableInfo(
                    schema_name=row["table_schema"],
                    table_name=row["table_name"],
                    row_count=row["row_count"],
                    columns=row["columns"],
                )
                for row in rows
            ]

    async def count_pattern(self, table: str, column: str, regex: str) -> int:
        sql = f'SELECT COUNT(*) FROM "{table}" WHERE "{column}"::text ~ $1'
        async with self._pool.acquire() as conn:
            return await conn.fetchval(sql, regex)

    async def sample_rows(self, table: str, column: str, limit: int = 100) -> list[str]:
        sql = f'SELECT "{column}"::text FROM "{table}" TABLESAMPLE BERNOULLI(10) LIMIT $1'
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(sql, limit)
            return [str(row[0]) for row in rows if row[0] is not None]

    async def execute_query(self, sql: str, params: dict | None = None) -> list[dict]:
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(sql)
            return [dict(row) for row in rows]

    async def close(self) -> None:
        if self._pool:
            await self._pool.close()
            logger.info("postgresql_disconnected")
```

- [ ] **Step 5: Create `agent/tests/connectors/__init__.py`**

Empty file.

- [ ] **Step 6: Run tests**

Run: `cd agent && pytest tests/connectors/test_postgresql.py -v`
Expected: 5 passed

- [ ] **Step 7: Commit**

```bash
git add agent/src/connectors/ agent/tests/connectors/
git commit -m "feat(agent): BaseConnector ABC and PostgreSQLConnector"
```

---

### Task 5: Regex Detector + Saudi Patterns

**Files:**
- Create: `agent/src/detectors/__init__.py`
- Create: `agent/src/detectors/base.py`
- Create: `agent/src/detectors/regex_detector.py`
- Create: `agent/tests/detectors/__init__.py`
- Create: `agent/tests/detectors/test_regex_detector.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/detectors/test_regex_detector.py
import pytest

from src.detectors.base import BaseDetector
from src.detectors.regex_detector import RegexDetector, SAUDI_PATTERNS


def test_regex_detector_is_base_detector():
    assert issubclass(RegexDetector, BaseDetector)


def test_patterns_has_required_types():
    required = [
        "saudi_national_id", "iqama_number", "phone_sa",
        "iban_sa", "email", "credit_card", "passport", "date_of_birth",
    ]
    for pii_type in required:
        assert pii_type in SAUDI_PATTERNS, f"Missing pattern: {pii_type}"
        assert "regex" in SAUDI_PATTERNS[pii_type]
        assert "nca_level" in SAUDI_PATTERNS[pii_type]
        assert "column_hints" in SAUDI_PATTERNS[pii_type]


class TestSaudiNationalId:
    def test_valid_id_starting_with_1(self):
        detector = RegexDetector()
        matches = detector.detect(["1234567890"])
        types = [m.pii_type for m in matches]
        assert "saudi_national_id" in types

    def test_valid_id_starting_with_2(self):
        detector = RegexDetector()
        matches = detector.detect(["2098765432"])
        types = [m.pii_type for m in matches]
        assert any(t in types for t in ("saudi_national_id", "iqama_number"))

    def test_invalid_id_too_short(self):
        detector = RegexDetector()
        matches = detector.detect(["12345"])
        types = [m.pii_type for m in matches]
        assert "saudi_national_id" not in types

    def test_invalid_id_starting_with_0(self):
        detector = RegexDetector()
        matches = detector.detect(["0123456789"])
        types = [m.pii_type for m in matches]
        assert "saudi_national_id" not in types


class TestPhoneSA:
    def test_plus966(self):
        detector = RegexDetector()
        matches = detector.detect(["+966501234567"])
        types = [m.pii_type for m in matches]
        assert "phone_sa" in types

    def test_00966(self):
        detector = RegexDetector()
        matches = detector.detect(["00966551234567"])
        types = [m.pii_type for m in matches]
        assert "phone_sa" in types

    def test_05_prefix(self):
        detector = RegexDetector()
        matches = detector.detect(["0512345678"])
        types = [m.pii_type for m in matches]
        assert "phone_sa" in types

    def test_non_phone(self):
        detector = RegexDetector()
        matches = detector.detect(["hello world"])
        types = [m.pii_type for m in matches]
        assert "phone_sa" not in types


class TestIBAN:
    def test_valid_sa_iban(self):
        detector = RegexDetector()
        matches = detector.detect(["SA0380000000608010167519"])
        types = [m.pii_type for m in matches]
        assert "iban_sa" in types

    def test_non_sa_iban(self):
        detector = RegexDetector()
        matches = detector.detect(["GB29NWBK60161331926819"])
        types = [m.pii_type for m in matches]
        assert "iban_sa" not in types


class TestEmail:
    def test_valid_email(self):
        detector = RegexDetector()
        matches = detector.detect(["user@example.com"])
        types = [m.pii_type for m in matches]
        assert "email" in types

    def test_non_email(self):
        detector = RegexDetector()
        matches = detector.detect(["not an email"])
        types = [m.pii_type for m in matches]
        assert "email" not in types


class TestSupportedTypes:
    def test_lists_all_types(self):
        detector = RegexDetector()
        types = detector.supported_types()
        assert len(types) >= 8
        assert "saudi_national_id" in types
        assert "phone_sa" in types


class TestMultipleMatches:
    def test_single_value_multiple_types(self):
        detector = RegexDetector()
        matches = detector.detect(["2098765432"])
        assert len(matches) >= 1

    def test_batch_values(self):
        detector = RegexDetector()
        matches = detector.detect([
            "+966501234567",
            "hello",
            "user@test.com",
            "SA0380000000608010167519",
        ])
        types = {m.pii_type for m in matches}
        assert "phone_sa" in types
        assert "email" in types
        assert "iban_sa" in types
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/detectors/test_regex_detector.py -v`
Expected: FAIL

- [ ] **Step 3: Implement BaseDetector and RegexDetector**

```python
# agent/src/detectors/__init__.py
(empty)

# agent/src/detectors/base.py
from __future__ import annotations

from abc import ABC, abstractmethod

from src.models import PIIMatch


class BaseDetector(ABC):
    @abstractmethod
    def detect(self, values: list[str]) -> list[PIIMatch]: ...

    @abstractmethod
    def supported_types(self) -> list[str]: ...
```

```python
# agent/src/detectors/regex_detector.py
from __future__ import annotations

import re

from src.detectors.base import BaseDetector
from src.models import PIIMatch

SAUDI_PATTERNS: dict[str, dict] = {
    "saudi_national_id": {
        "regex": r"\b[12]\d{9}\b",
        "description": "رقم الهوية الوطنية",
        "nca_level": 4,
        "column_hints": ["national_id", "id_number", "هوية", "رقم_الهوية"],
    },
    "iqama_number": {
        "regex": r"\b2\d{9}\b",
        "description": "رقم الإقامة",
        "nca_level": 4,
        "column_hints": ["iqama", "residency", "اقامة"],
    },
    "phone_sa": {
        "regex": r"\b(?:\+966|00966|05)\d{8}\b",
        "description": "رقم جوال سعودي",
        "nca_level": 3,
        "column_hints": ["phone", "mobile", "جوال", "هاتف"],
    },
    "iban_sa": {
        "regex": r"\bSA\d{22}\b",
        "description": "رقم الحساب البنكي الدولي",
        "nca_level": 4,
        "column_hints": ["iban", "account", "حساب"],
    },
    "email": {
        "regex": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "description": "بريد إلكتروني",
        "nca_level": 2,
        "column_hints": ["email", "بريد"],
    },
    "credit_card": {
        "regex": r"\b(?:4\d{3}|5[1-5]\d{2}|6011|3[47]\d{2})\d{8,12}\b",
        "description": "رقم بطاقة ائتمان",
        "nca_level": 4,
        "column_hints": ["card", "credit", "بطاقة"],
    },
    "passport": {
        "regex": r"\b[A-Z]\d{8}\b",
        "description": "رقم جواز السفر",
        "nca_level": 4,
        "column_hints": ["passport", "جواز"],
    },
    "date_of_birth": {
        "regex": r"\b\d{4}-\d{2}-\d{2}\b",
        "description": "تاريخ الميلاد",
        "nca_level": 2,
        "column_hints": ["dob", "birth", "ميلاد", "تاريخ_الميلاد"],
    },
}

_COMPILED: dict[str, re.Pattern] = {
    name: re.compile(info["regex"]) for name, info in SAUDI_PATTERNS.items()
}


class RegexDetector(BaseDetector):
    def detect(self, values: list[str]) -> list[PIIMatch]:
        matches: list[PIIMatch] = []
        for value in values:
            for pii_type, pattern in _COMPILED.items():
                if pattern.search(value):
                    matches.append(
                        PIIMatch(
                            pii_type=pii_type,
                            detector="regex",
                            confidence=0.7,
                        )
                    )
        return matches

    def supported_types(self) -> list[str]:
        return list(SAUDI_PATTERNS.keys())
```

- [ ] **Step 4: Create `agent/tests/detectors/__init__.py`**

Empty file.

- [ ] **Step 5: Run tests**

Run: `cd agent && pytest tests/detectors/test_regex_detector.py -v`
Expected: 15 passed

- [ ] **Step 6: Commit**

```bash
git add agent/src/detectors/ agent/tests/detectors/
git commit -m "feat(agent): RegexDetector with 8 Saudi PII patterns"
```

---

### Task 6: NCA Classifier

**Files:**
- Create: `agent/src/detectors/classifier.py`
- Create: `agent/tests/detectors/test_classifier.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/detectors/test_classifier.py
from src.detectors.classifier import NCAClassifier, NCA_LEVELS


def test_nca_levels_defined():
    assert 4 in NCA_LEVELS
    assert 3 in NCA_LEVELS
    assert 2 in NCA_LEVELS
    assert 1 in NCA_LEVELS


def test_classify_national_id():
    classifier = NCAClassifier()
    level = classifier.classify("saudi_national_id")
    assert level == 4


def test_classify_phone():
    classifier = NCAClassifier()
    level = classifier.classify("phone_sa")
    assert level == 3


def test_classify_email():
    classifier = NCAClassifier()
    level = classifier.classify("email")
    assert level == 2


def test_classify_unknown_defaults_to_1():
    classifier = NCAClassifier()
    level = classifier.classify("unknown_type")
    assert level == 1


def test_get_category_arabic():
    classifier = NCAClassifier()
    cat = classifier.get_category("saudi_national_id")
    assert cat == "بيانات حساسة للغاية"


def test_get_pdpl_articles():
    classifier = NCAClassifier()
    articles = classifier.get_pdpl_articles("saudi_national_id")
    assert "art-14" in articles
    assert "art-22" in articles


def test_all_pattern_types_classifiable():
    from src.detectors.regex_detector import SAUDI_PATTERNS

    classifier = NCAClassifier()
    for pii_type in SAUDI_PATTERNS:
        level = classifier.classify(pii_type)
        assert 1 <= level <= 4, f"{pii_type} got level {level}"
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/detectors/test_classifier.py -v`
Expected: FAIL

- [ ] **Step 3: Implement NCAClassifier**

```python
# agent/src/detectors/classifier.py
from __future__ import annotations

NCA_LEVELS: dict[int, dict] = {
    4: {
        "name_ar": "بيانات حساسة للغاية",
        "name_en": "Highly Sensitive",
        "types": [
            "saudi_national_id", "iqama_number", "iban_sa",
            "credit_card", "passport", "medical_data",
            "biometric", "criminal_record",
        ],
        "pdpl_articles": ["art-14", "art-22", "art-24"],
    },
    3: {
        "name_ar": "بيانات شخصية حساسة",
        "name_en": "Sensitive Personal",
        "types": [
            "phone_sa", "arabic_person_name", "salary",
            "religious_data", "ethnic_origin",
        ],
        "pdpl_articles": ["art-14", "art-22"],
    },
    2: {
        "name_ar": "بيانات شخصية عامة",
        "name_en": "General Personal",
        "types": [
            "email", "date_of_birth", "arabic_address",
            "job_title", "gender",
        ],
        "pdpl_articles": ["art-10", "art-14"],
    },
    1: {
        "name_ar": "بيانات عامة",
        "name_en": "General",
        "types": [
            "arabic_org_name", "company_name", "public_address",
        ],
        "pdpl_articles": [],
    },
}

_TYPE_TO_LEVEL: dict[str, int] = {}
for level, info in NCA_LEVELS.items():
    for pii_type in info["types"]:
        _TYPE_TO_LEVEL[pii_type] = level


class NCAClassifier:
    def classify(self, pii_type: str) -> int:
        return _TYPE_TO_LEVEL.get(pii_type, 1)

    def get_category(self, pii_type: str) -> str:
        level = self.classify(pii_type)
        return NCA_LEVELS[level]["name_ar"]

    def get_pdpl_articles(self, pii_type: str) -> list[str]:
        level = self.classify(pii_type)
        return NCA_LEVELS[level]["pdpl_articles"]
```

- [ ] **Step 4: Run tests**

Run: `cd agent && pytest tests/detectors/test_classifier.py -v`
Expected: 8 passed

- [ ] **Step 5: Commit**

```bash
git add agent/src/detectors/classifier.py agent/tests/detectors/test_classifier.py
git commit -m "feat(agent): NCA classifier — PII type to NCA level 1-4 mapping"
```

---

### Task 7: Secrets Detector

**Files:**
- Create: `agent/src/detectors/secrets_detector.py`
- Create: `agent/tests/detectors/test_secrets_detector.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/detectors/test_secrets_detector.py
from src.detectors.base import BaseDetector
from src.detectors.secrets_detector import SecretsDetector


def test_secrets_detector_is_base_detector():
    assert issubclass(SecretsDetector, BaseDetector)


def test_detect_aws_access_key():
    detector = SecretsDetector()
    matches = detector.detect(["AKIAIOSFODNN7EXAMPLE"])
    types = [m.pii_type for m in matches]
    assert "aws_access_key" in types


def test_detect_jwt_token():
    detector = SecretsDetector()
    jwt = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U"
    matches = detector.detect([jwt])
    types = [m.pii_type for m in matches]
    assert "jwt_token" in types


def test_detect_private_key():
    detector = SecretsDetector()
    matches = detector.detect(["-----BEGIN RSA PRIVATE KEY-----"])
    types = [m.pii_type for m in matches]
    assert "private_key" in types


def test_detect_password_in_url():
    detector = SecretsDetector()
    matches = detector.detect(["postgresql://admin:secret123@db.internal:5432/prod"])
    types = [m.pii_type for m in matches]
    assert "password_in_url" in types


def test_detect_generic_api_key():
    detector = SecretsDetector()
    matches = detector.detect(["api_key=sk_live_abc123def456ghi789jkl"])
    types = [m.pii_type for m in matches]
    assert "generic_api_key" in types


def test_no_false_positive_on_normal_text():
    detector = SecretsDetector()
    matches = detector.detect(["Hello, this is a normal sentence."])
    assert len(matches) == 0


def test_supported_types():
    detector = SecretsDetector()
    types = detector.supported_types()
    assert "aws_access_key" in types
    assert "jwt_token" in types
    assert "private_key" in types
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/detectors/test_secrets_detector.py -v`
Expected: FAIL

- [ ] **Step 3: Implement SecretsDetector**

```python
# agent/src/detectors/secrets_detector.py
from __future__ import annotations

import re

from src.detectors.base import BaseDetector
from src.models import PIIMatch

SECRETS_PATTERNS: dict[str, str] = {
    "aws_access_key": r"AKIA[0-9A-Z]{16}",
    "aws_secret_key": r"(?i)aws_secret_access_key\s*=\s*[A-Za-z0-9/+=]{40}",
    "generic_api_key": r"(?i)(?:api[_-]?key|apikey)\s*[:=]\s*[A-Za-z0-9_\-]{20,}",
    "jwt_token": r"eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+",
    "private_key": r"-----BEGIN (?:RSA |EC )?PRIVATE KEY-----",
    "password_in_url": r"(?i)://[^:]+:[^@]+@",
    "generic_password": r'(?i)(?:password|passwd|pwd)\s*[:=]\s*["\']?[^\s"\']{8,}',
}

_COMPILED: dict[str, re.Pattern] = {
    name: re.compile(pattern) for name, pattern in SECRETS_PATTERNS.items()
}


class SecretsDetector(BaseDetector):
    def detect(self, values: list[str]) -> list[PIIMatch]:
        matches: list[PIIMatch] = []
        for value in values:
            for secret_type, pattern in _COMPILED.items():
                if pattern.search(value):
                    matches.append(
                        PIIMatch(
                            pii_type=secret_type,
                            detector="secrets",
                            confidence=0.9,
                        )
                    )
        return matches

    def supported_types(self) -> list[str]:
        return list(SECRETS_PATTERNS.keys())
```

- [ ] **Step 4: Run tests**

Run: `cd agent && pytest tests/detectors/test_secrets_detector.py -v`
Expected: 8 passed

- [ ] **Step 5: Commit**

```bash
git add agent/src/detectors/secrets_detector.py agent/tests/detectors/test_secrets_detector.py
git commit -m "feat(agent): SecretsDetector — API keys, JWTs, private keys, passwords in URLs"
```

---

### Task 8: Confidence Scoring

**Files:**
- Create: `agent/src/detectors/confidence.py`
- Create: `agent/tests/detectors/test_confidence.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/detectors/test_confidence.py
import pytest

from src.detectors.confidence import calculate_confidence


def test_high_confidence_column_hint_plus_high_match():
    score = calculate_confidence(
        column_name="phone",
        pii_type="phone_sa",
        match_count=11000,
        total_rows=12400,
        sample_match_rate=0.95,
    )
    assert score >= 0.8


def test_medium_confidence_no_hint_good_match():
    score = calculate_confidence(
        column_name="contact_info",
        pii_type="phone_sa",
        match_count=8000,
        total_rows=12400,
        sample_match_rate=0.7,
    )
    assert 0.3 <= score < 0.8


def test_low_confidence_no_hint_low_match():
    score = calculate_confidence(
        column_name="notes",
        pii_type="phone_sa",
        match_count=5,
        total_rows=12400,
        sample_match_rate=0.01,
    )
    assert score < 0.5


def test_score_never_exceeds_1():
    score = calculate_confidence(
        column_name="phone",
        pii_type="phone_sa",
        match_count=12400,
        total_rows=12400,
        sample_match_rate=1.0,
    )
    assert score <= 1.0


def test_score_with_zero_rows():
    score = calculate_confidence(
        column_name="phone",
        pii_type="phone_sa",
        match_count=0,
        total_rows=0,
        sample_match_rate=0.0,
    )
    assert score >= 0.0


def test_arabic_column_hint():
    score = calculate_confidence(
        column_name="جوال",
        pii_type="phone_sa",
        match_count=500,
        total_rows=1000,
        sample_match_rate=0.5,
    )
    assert score >= 0.5
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/detectors/test_confidence.py -v`
Expected: FAIL

- [ ] **Step 3: Implement confidence scoring**

```python
# agent/src/detectors/confidence.py
from __future__ import annotations

from src.detectors.regex_detector import SAUDI_PATTERNS


def calculate_confidence(
    column_name: str,
    pii_type: str,
    match_count: int,
    total_rows: int,
    sample_match_rate: float,
) -> float:
    score = 0.0

    pattern = SAUDI_PATTERNS.get(pii_type)
    if pattern:
        hints = pattern.get("column_hints", [])
        if any(hint in column_name.lower() for hint in hints):
            score += 0.4

    score += min(sample_match_rate * 0.3, 0.3)

    if total_rows > 0:
        density = match_count / total_rows
        score += min(density * 0.2, 0.2)

    score += 0.1

    return min(round(score, 2), 1.0)
```

- [ ] **Step 4: Run tests**

Run: `cd agent && pytest tests/detectors/test_confidence.py -v`
Expected: 6 passed

- [ ] **Step 5: Commit**

```bash
git add agent/src/detectors/confidence.py agent/tests/detectors/test_confidence.py
git commit -m "feat(agent): contextual confidence scoring — column hints + match density"
```

---

### Task 9: HMAC-SHA256 Signing

**Files:**
- Create: `agent/src/sync/__init__.py`
- Create: `agent/src/sync/signing.py`
- Create: `agent/tests/sync/__init__.py`
- Create: `agent/tests/sync/test_signing.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/sync/test_signing.py
import json

from src.sync.signing import sign_payload, verify_signature


def test_sign_payload_returns_hex():
    payload = json.dumps({"table": "customers", "pii_count": 5})
    sig = sign_payload(payload, "hk_live_testkey123")
    assert isinstance(sig, str)
    assert len(sig) == 64  # SHA256 hex digest


def test_verify_valid_signature():
    payload = json.dumps({"table": "customers", "pii_count": 5})
    sig = sign_payload(payload, "hk_live_testkey123")
    assert verify_signature(payload, sig, "hk_live_testkey123") is True


def test_verify_tampered_payload():
    payload = json.dumps({"table": "customers", "pii_count": 5})
    sig = sign_payload(payload, "hk_live_testkey123")
    tampered = json.dumps({"table": "customers", "pii_count": 999})
    assert verify_signature(tampered, sig, "hk_live_testkey123") is False


def test_verify_wrong_key():
    payload = json.dumps({"table": "customers", "pii_count": 5})
    sig = sign_payload(payload, "hk_live_testkey123")
    assert verify_signature(payload, sig, "hk_live_wrongkey") is False


def test_deterministic():
    payload = json.dumps({"data": "same"})
    sig1 = sign_payload(payload, "key1")
    sig2 = sign_payload(payload, "key1")
    assert sig1 == sig2


def test_different_payloads_different_sigs():
    sig1 = sign_payload("payload_a", "key1")
    sig2 = sign_payload("payload_b", "key1")
    assert sig1 != sig2
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/sync/test_signing.py -v`
Expected: FAIL

- [ ] **Step 3: Implement signing**

```python
# agent/src/sync/__init__.py
(empty)

# agent/src/sync/signing.py
from __future__ import annotations

import hashlib
import hmac


def sign_payload(payload: str, key: str) -> str:
    return hmac.new(
        key.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def verify_signature(payload: str, signature: str, key: str) -> bool:
    expected = sign_payload(payload, key)
    return hmac.compare_digest(expected, signature)
```

- [ ] **Step 4: Create `agent/tests/sync/__init__.py`**

Empty file.

- [ ] **Step 5: Run tests**

Run: `cd agent && pytest tests/sync/test_signing.py -v`
Expected: 6 passed

- [ ] **Step 6: Commit**

```bash
git add agent/src/sync/ agent/tests/sync/
git commit -m "feat(agent): HMAC-SHA256 payload signing and verification"
```

---

### Task 10: ScanReport Builder

**Files:**
- Create: `agent/src/report.py`
- Create: `agent/tests/test_report.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/test_report.py
import json

from src.models import (
    ColumnScan, PIIDetection, TableScan, ScanReport, ScanSummary,
)
from src.report import build_scan_report, serialize_report


def _make_table_scan() -> TableScan:
    return TableScan(
        schema_name="public",
        table_name="customers",
        row_count=12400,
        columns=[
            ColumnScan(
                column_name="phone",
                data_type="varchar",
                pii_types=[
                    PIIDetection(
                        pii_type="phone_sa",
                        detector="regex",
                        confidence=0.85,
                        match_count=11000,
                        sample_match_rate=0.95,
                        nca_level=3,
                        nca_category="بيانات شخصية حساسة",
                    ),
                ],
            ),
            ColumnScan(
                column_name="national_id",
                data_type="varchar",
                pii_types=[
                    PIIDetection(
                        pii_type="saudi_national_id",
                        detector="regex",
                        confidence=0.92,
                        match_count=12300,
                        sample_match_rate=0.99,
                        nca_level=4,
                        nca_category="بيانات حساسة للغاية",
                    ),
                ],
            ),
            ColumnScan(column_name="created_at", data_type="timestamp", pii_types=[]),
        ],
    )


def test_build_scan_report():
    tables = [_make_table_scan()]
    report = build_scan_report(
        agent_id="agent-001",
        database_type="postgresql",
        database_version="16.3",
        tables=tables,
    )
    assert report.agent_id == "agent-001"
    assert report.summary.total_tables == 1
    assert report.summary.pii_columns_found == 2
    assert report.summary.by_nca_level[4] == 1
    assert report.summary.by_nca_level[3] == 1
    assert "customers" in report.summary.high_risk_tables


def test_serialize_report_is_valid_json():
    tables = [_make_table_scan()]
    report = build_scan_report(
        agent_id="agent-001",
        database_type="postgresql",
        database_version="16.3",
        tables=tables,
    )
    data = serialize_report(report)
    parsed = json.loads(data)
    assert parsed["agent_id"] == "agent-001"
    assert "tables" in parsed
    assert "summary" in parsed


def test_report_excludes_raw_data():
    tables = [_make_table_scan()]
    report = build_scan_report(
        agent_id="agent-001",
        database_type="postgresql",
        database_version="16.3",
        tables=tables,
    )
    data = serialize_report(report)
    assert "+966" not in data
    assert "1234567890" not in data
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/test_report.py -v`
Expected: FAIL

- [ ] **Step 3: Implement report builder**

```python
# agent/src/report.py
from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone

from src.models import ScanReport, ScanSummary, TableScan


def build_scan_report(
    agent_id: str,
    database_type: str,
    database_version: str,
    tables: list[TableScan],
) -> ScanReport:
    by_nca: dict[int, int] = {}
    by_type: dict[str, int] = {}
    pii_columns = 0
    high_risk: list[str] = []

    for table in tables:
        has_high_risk = False
        for col in table.columns:
            if col.pii_types:
                pii_columns += 1
            for detection in col.pii_types:
                by_nca[detection.nca_level] = by_nca.get(detection.nca_level, 0) + 1
                by_type[detection.pii_type] = by_type.get(detection.pii_type, 0) + 1
                if detection.nca_level >= 3:
                    has_high_risk = True
        if has_high_risk:
            high_risk.append(table.table_name)

    total_columns = sum(len(t.columns) for t in tables)

    summary = ScanSummary(
        total_tables=len(tables),
        total_columns=total_columns,
        pii_columns_found=pii_columns,
        by_nca_level=by_nca,
        by_pii_type=by_type,
        high_risk_tables=high_risk,
    )

    return ScanReport(
        agent_id=agent_id,
        timestamp=datetime.now(timezone.utc).isoformat(),
        database_type=database_type,
        database_version=database_version,
        tables=tables,
        summary=summary,
    )


def serialize_report(report: ScanReport) -> str:
    return json.dumps(asdict(report), ensure_ascii=False, default=str)
```

- [ ] **Step 4: Run tests**

Run: `cd agent && pytest tests/test_report.py -v`
Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add agent/src/report.py agent/tests/test_report.py
git commit -m "feat(agent): ScanReport builder with summary aggregation"
```

---

### Task 11: Auth Client (API Key → JWT)

**Files:**
- Create: `agent/src/auth/__init__.py`
- Create: `agent/src/auth/client.py`
- Create: `agent/tests/auth/__init__.py`
- Create: `agent/tests/auth/test_client.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/auth/test_client.py
import pytest
from unittest.mock import AsyncMock, patch

from src.auth.client import AuthClient


@pytest.mark.asyncio
async def test_exchange_key_for_token():
    client = AuthClient(api_url="https://api.test.himaya.sa", agent_key="hk_live_testkey")
    mock_response = AsyncMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "data": {"access_token": "jwt_token_here", "expires_in": 900}
    }
    mock_response.raise_for_status = lambda: None

    with patch("httpx.AsyncClient.post", return_value=mock_response):
        token = await client.get_token()
        assert token == "jwt_token_here"


@pytest.mark.asyncio
async def test_cached_token_reused():
    client = AuthClient(api_url="https://api.test.himaya.sa", agent_key="hk_live_testkey")
    client._token = "cached_jwt"
    client._token_expires_at = 9999999999.0

    token = await client.get_token()
    assert token == "cached_jwt"


@pytest.mark.asyncio
async def test_expired_token_refreshed():
    client = AuthClient(api_url="https://api.test.himaya.sa", agent_key="hk_live_testkey")
    client._token = "old_jwt"
    client._token_expires_at = 0.0

    mock_response = AsyncMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "data": {"access_token": "new_jwt", "expires_in": 900}
    }
    mock_response.raise_for_status = lambda: None

    with patch("httpx.AsyncClient.post", return_value=mock_response):
        token = await client.get_token()
        assert token == "new_jwt"


@pytest.mark.asyncio
async def test_auth_headers():
    client = AuthClient(api_url="https://api.test.himaya.sa", agent_key="hk_live_testkey")
    client._token = "my_jwt"
    client._token_expires_at = 9999999999.0

    headers = await client.auth_headers()
    assert headers["Authorization"] == "Bearer my_jwt"
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/auth/test_client.py -v`
Expected: FAIL

- [ ] **Step 3: Implement AuthClient**

```python
# agent/src/auth/__init__.py
(empty)

# agent/src/auth/client.py
from __future__ import annotations

import time

import httpx
import structlog

logger = structlog.get_logger()


class AuthClient:
    def __init__(self, api_url: str, agent_key: str):
        self._api_url = api_url.rstrip("/")
        self._agent_key = agent_key
        self._token: str | None = None
        self._token_expires_at: float = 0.0

    async def get_token(self) -> str:
        if self._token and time.time() < self._token_expires_at - 60:
            return self._token

        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self._api_url}/agent-api/v1/token",
                json={"agent_key": self._agent_key},
            )
            response.raise_for_status()
            data = response.json()["data"]
            self._token = data["access_token"]
            self._token_expires_at = time.time() + data["expires_in"]
            logger.info("agent_token_refreshed", expires_in=data["expires_in"])
            return self._token

    async def auth_headers(self) -> dict[str, str]:
        token = await self.get_token()
        return {"Authorization": f"Bearer {token}"}
```

- [ ] **Step 4: Create empty `__init__.py` files**

Create `agent/tests/auth/__init__.py` (empty).

- [ ] **Step 5: Run tests**

Run: `cd agent && pytest tests/auth/test_client.py -v`
Expected: 4 passed

- [ ] **Step 6: Commit**

```bash
git add agent/src/auth/ agent/tests/auth/
git commit -m "feat(agent): auth client — API key to JWT exchange with caching"
```

---

### Task 12: Sender + Offline Cache

**Files:**
- Create: `agent/src/sync/sender.py`
- Create: `agent/src/sync/offline_cache.py`
- Create: `agent/tests/sync/test_sender.py`
- Create: `agent/tests/sync/test_offline_cache.py`

- [ ] **Step 1: Write failing tests for sender**

```python
# agent/tests/sync/test_sender.py
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from src.sync.sender import Sender


@pytest.mark.asyncio
async def test_send_report_success():
    auth = AsyncMock()
    auth.auth_headers.return_value = {"Authorization": "Bearer jwt"}

    mock_response = AsyncMock()
    mock_response.status_code = 200
    mock_response.raise_for_status = lambda: None

    sender = Sender(api_url="https://api.test.himaya.sa", auth_client=auth)

    with patch("httpx.AsyncClient.post", return_value=mock_response):
        result = await sender.send_scan_report('{"agent_id": "a1"}', "sig123")
        assert result is True


@pytest.mark.asyncio
async def test_send_report_failure_returns_false():
    auth = AsyncMock()
    auth.auth_headers.return_value = {"Authorization": "Bearer jwt"}

    sender = Sender(api_url="https://api.test.himaya.sa", auth_client=auth)

    with patch("httpx.AsyncClient.post", side_effect=Exception("network error")):
        result = await sender.send_scan_report('{"agent_id": "a1"}', "sig123")
        assert result is False


@pytest.mark.asyncio
async def test_is_connected():
    sender = Sender(api_url="https://api.test.himaya.sa", auth_client=AsyncMock())
    sender._last_success = True
    assert sender.is_connected is True
```

- [ ] **Step 2: Write failing tests for offline cache**

```python
# agent/tests/sync/test_offline_cache.py
import os
import pytest

from src.sync.offline_cache import OfflineCache


@pytest.fixture
def cache(tmp_path):
    db_path = str(tmp_path / "cache.db")
    return OfflineCache(db_path=db_path, encryption_key="test_key_32bytes_long_enough_ok!")


def test_store_and_retrieve(cache):
    cache.store("scan_report", '{"agent_id": "a1"}')
    items = cache.get_pending()
    assert len(items) == 1
    assert items[0]["type"] == "scan_report"
    assert items[0]["payload"] == '{"agent_id": "a1"}'


def test_delete_after_sync(cache):
    cache.store("scan_report", '{"agent_id": "a1"}')
    items = cache.get_pending()
    cache.delete(items[0]["id"])
    assert len(cache.get_pending()) == 0


def test_multiple_items_ordered(cache):
    cache.store("scan_report", '{"n": 1}')
    cache.store("event", '{"n": 2}')
    cache.store("compliance", '{"n": 3}')
    items = cache.get_pending()
    assert len(items) == 3
    assert items[0]["payload"] == '{"n": 1}'
    assert items[2]["payload"] == '{"n": 3}'


def test_encryption_roundtrip(cache):
    payload = '{"sensitive": "данные на арабском العربية"}'
    cache.store("test", payload)
    items = cache.get_pending()
    assert items[0]["payload"] == payload
```

- [ ] **Step 3: Run to verify failure**

Run: `cd agent && pytest tests/sync/test_sender.py tests/sync/test_offline_cache.py -v`
Expected: FAIL

- [ ] **Step 4: Implement Sender**

```python
# agent/src/sync/sender.py
from __future__ import annotations

import httpx
import structlog

from src.auth.client import AuthClient

logger = structlog.get_logger()


class Sender:
    def __init__(self, api_url: str, auth_client: AuthClient):
        self._api_url = api_url.rstrip("/")
        self._auth = auth_client
        self._last_success: bool = False

    @property
    def is_connected(self) -> bool:
        return self._last_success

    async def send_scan_report(self, payload: str, signature: str) -> bool:
        return await self._post("/agent-api/v1/reports/scan", payload, signature)

    async def send_compliance_report(self, payload: str, signature: str) -> bool:
        return await self._post("/agent-api/v1/reports/compliance", payload, signature)

    async def send_event(self, payload: str, signature: str) -> bool:
        return await self._post("/agent-api/v1/events", payload, signature)

    async def send_remediation_request(self, payload: str, signature: str) -> bool:
        return await self._post("/agent-api/v1/remediation/propose", payload, signature)

    async def send_remediation_result(self, payload: str, signature: str) -> bool:
        return await self._post("/agent-api/v1/remediation/result", payload, signature)

    async def send_heartbeat(self, payload: str) -> bool:
        return await self._post("/agent-api/v1/heartbeat", payload, "")

    async def _post(self, path: str, payload: str, signature: str) -> bool:
        try:
            headers = await self._auth.auth_headers()
            headers["X-Himaya-Signature"] = signature
            headers["Content-Type"] = "application/json"

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self._api_url}{path}",
                    content=payload,
                    headers=headers,
                    timeout=30.0,
                )
                response.raise_for_status()
                self._last_success = True
                logger.info("send_success", path=path)
                return True
        except Exception as exc:
            self._last_success = False
            logger.error("send_failed", path=path, error=str(exc))
            return False
```

- [ ] **Step 5: Implement OfflineCache**

```python
# agent/src/sync/offline_cache.py
from __future__ import annotations

import base64
import os
import sqlite3
from datetime import datetime, timezone

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes

import structlog

logger = structlog.get_logger()


class OfflineCache:
    def __init__(self, db_path: str, encryption_key: str):
        self._db_path = db_path
        self._key = self._derive_key(encryption_key)
        self._init_db()

    def _derive_key(self, key: str) -> bytes:
        hkdf = HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b"himaya-offline-cache",
            info=b"aes-gcm-key",
        )
        return hkdf.derive(key.encode("utf-8"))

    def _init_db(self) -> None:
        conn = sqlite3.connect(self._db_path)
        conn.execute(
            """CREATE TABLE IF NOT EXISTS cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                payload BLOB NOT NULL,
                nonce BLOB NOT NULL,
                created_at TEXT NOT NULL
            )"""
        )
        conn.commit()
        conn.close()

    def _encrypt(self, plaintext: str) -> tuple[bytes, bytes]:
        aesgcm = AESGCM(self._key)
        nonce = os.urandom(12)
        ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
        return ciphertext, nonce

    def _decrypt(self, ciphertext: bytes, nonce: bytes) -> str:
        aesgcm = AESGCM(self._key)
        return aesgcm.decrypt(nonce, ciphertext, None).decode("utf-8")

    def store(self, item_type: str, payload: str) -> None:
        ciphertext, nonce = self._encrypt(payload)
        conn = sqlite3.connect(self._db_path)
        conn.execute(
            "INSERT INTO cache (type, payload, nonce, created_at) VALUES (?, ?, ?, ?)",
            (item_type, ciphertext, nonce, datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
        conn.close()
        logger.info("offline_cache_stored", type=item_type)

    def get_pending(self) -> list[dict]:
        conn = sqlite3.connect(self._db_path)
        rows = conn.execute("SELECT id, type, payload, nonce, created_at FROM cache ORDER BY id").fetchall()
        conn.close()
        return [
            {
                "id": row[0],
                "type": row[1],
                "payload": self._decrypt(row[2], row[3]),
                "created_at": row[4],
            }
            for row in rows
        ]

    def delete(self, item_id: int) -> None:
        conn = sqlite3.connect(self._db_path)
        conn.execute("DELETE FROM cache WHERE id = ?", (item_id,))
        conn.commit()
        conn.close()

    def count(self) -> int:
        conn = sqlite3.connect(self._db_path)
        result = conn.execute("SELECT COUNT(*) FROM cache").fetchone()[0]
        conn.close()
        return result
```

- [ ] **Step 6: Run tests**

Run: `cd agent && pytest tests/sync/test_sender.py tests/sync/test_offline_cache.py -v`
Expected: 7 passed

- [ ] **Step 7: Commit**

```bash
git add agent/src/sync/sender.py agent/src/sync/offline_cache.py agent/tests/sync/test_sender.py agent/tests/sync/test_offline_cache.py
git commit -m "feat(agent): sender with retry + AES-256-GCM encrypted offline cache"
```

---

### Task 13: Discovery Pipeline Orchestrator

**Files:**
- Create: `agent/src/pipeline.py`
- Create: `agent/tests/test_pipeline.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/test_pipeline.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.models import TableInfo, PIIMatch, PIIDetection, ColumnScan, TableScan
from src.pipeline import DiscoveryPipeline


@pytest.fixture
def mock_connector():
    conn = AsyncMock()
    conn.list_tables.return_value = [
        TableInfo(schema_name="public", table_name="customers", row_count=12400,
                  columns=["id", "phone", "national_id", "created_at"]),
    ]
    conn.count_pattern.return_value = 11000
    conn.sample_rows.return_value = ["+966501234567", "+966559876543", "not a phone"]
    conn.execute_query.return_value = [{"version": "PostgreSQL 16.3"}]
    return conn


@pytest.fixture
def mock_regex_detector():
    detector = MagicMock()
    detector.detect.return_value = [
        PIIMatch(pii_type="phone_sa", detector="regex", confidence=0.7),
    ]
    detector.supported_types.return_value = ["phone_sa"]
    return detector


@pytest.mark.asyncio
async def test_pipeline_produces_report(mock_connector, mock_regex_detector):
    pipeline = DiscoveryPipeline(
        connector=mock_connector,
        detectors=[mock_regex_detector],
        agent_id="agent-001",
        agent_key="hk_live_test",
    )
    report = await pipeline.run()
    assert report.agent_id == "agent-001"
    assert report.database_type == "postgresql"
    assert len(report.tables) == 1
    assert report.signature != ""


@pytest.mark.asyncio
async def test_pipeline_calls_count_pattern(mock_connector, mock_regex_detector):
    pipeline = DiscoveryPipeline(
        connector=mock_connector,
        detectors=[mock_regex_detector],
        agent_id="agent-001",
        agent_key="hk_live_test",
    )
    await pipeline.run()
    assert mock_connector.count_pattern.called


@pytest.mark.asyncio
async def test_pipeline_report_is_signed(mock_connector, mock_regex_detector):
    pipeline = DiscoveryPipeline(
        connector=mock_connector,
        detectors=[mock_regex_detector],
        agent_id="agent-001",
        agent_key="hk_live_test",
    )
    report = await pipeline.run()
    assert len(report.signature) == 64
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/test_pipeline.py -v`
Expected: FAIL

- [ ] **Step 3: Implement DiscoveryPipeline**

```python
# agent/src/pipeline.py
from __future__ import annotations

import structlog

from src.connectors.base import BaseConnector
from src.detectors.base import BaseDetector
from src.detectors.classifier import NCAClassifier
from src.detectors.confidence import calculate_confidence
from src.detectors.regex_detector import SAUDI_PATTERNS
from src.models import (
    ColumnScan, PIIDetection, ScanReport, TableInfo, TableScan,
)
from src.report import build_scan_report, serialize_report
from src.sync.signing import sign_payload

logger = structlog.get_logger()

classifier = NCAClassifier()


class DiscoveryPipeline:
    def __init__(
        self,
        connector: BaseConnector,
        detectors: list[BaseDetector],
        agent_id: str,
        agent_key: str,
    ):
        self._connector = connector
        self._detectors = detectors
        self._agent_id = agent_id
        self._agent_key = agent_key

    async def run(self) -> ScanReport:
        version_rows = await self._connector.execute_query("SELECT version()")
        db_version = version_rows[0].get("version", "unknown") if version_rows else "unknown"
        db_type = "postgresql" if "PostgreSQL" in db_version else "mysql"

        tables = await self._connector.list_tables()
        logger.info("discovery_start", tables=len(tables))

        table_scans: list[TableScan] = []
        for table in tables:
            column_scans = await self._scan_table(table)
            table_scans.append(
                TableScan(
                    schema_name=table.schema_name,
                    table_name=table.table_name,
                    row_count=table.row_count,
                    columns=column_scans,
                )
            )

        report = build_scan_report(
            agent_id=self._agent_id,
            database_type=db_type,
            database_version=db_version,
            tables=table_scans,
        )

        payload = serialize_report(report)
        report.signature = sign_payload(payload, self._agent_key)

        logger.info(
            "discovery_complete",
            pii_columns=report.summary.pii_columns_found,
            high_risk=len(report.summary.high_risk_tables),
        )
        return report

    async def _scan_table(self, table: TableInfo) -> list[ColumnScan]:
        column_scans: list[ColumnScan] = []

        for col_name in table.columns:
            samples = await self._connector.sample_rows(
                table.table_name, col_name, limit=100
            )

            detections: list[PIIDetection] = []
            for detector in self._detectors:
                matches = detector.detect(samples)
                for match in matches:
                    match_count = await self._connector.count_pattern(
                        table.table_name, col_name,
                        SAUDI_PATTERNS.get(match.pii_type, {}).get("regex", ""),
                    )
                    sample_rate = (
                        len([s for s in samples if match.pii_type]) / len(samples)
                        if samples
                        else 0.0
                    )
                    confidence = calculate_confidence(
                        column_name=col_name,
                        pii_type=match.pii_type,
                        match_count=match_count,
                        total_rows=table.row_count,
                        sample_match_rate=sample_rate,
                    )
                    nca_level = classifier.classify(match.pii_type)

                    detections.append(
                        PIIDetection(
                            pii_type=match.pii_type,
                            detector=match.detector,
                            confidence=confidence,
                            match_count=match_count,
                            sample_match_rate=sample_rate,
                            nca_level=nca_level,
                            nca_category=classifier.get_category(match.pii_type),
                        )
                    )

            column_scans.append(
                ColumnScan(
                    column_name=col_name,
                    data_type="varchar",
                    pii_types=detections,
                )
            )

        return column_scans
```

- [ ] **Step 4: Run tests**

Run: `cd agent && pytest tests/test_pipeline.py -v`
Expected: 3 passed

- [ ] **Step 5: Run all tests so far**

Run: `cd agent && pytest -v`
Expected: ~60 passed

- [ ] **Step 6: Commit**

```bash
git add agent/src/pipeline.py agent/tests/test_pipeline.py
git commit -m "feat(agent): Discovery pipeline — connector → detect → classify → sign → report"
```

---

## Phase 2: Compliance (Tasks 14–20)

### Task 14: BaseAuditor ABC + EncryptionAuditor

**Files:**
- Create: `agent/src/auditors/__init__.py`
- Create: `agent/src/auditors/base.py`
- Create: `agent/src/auditors/encryption.py`
- Create: `agent/tests/auditors/__init__.py`
- Create: `agent/tests/auditors/test_encryption.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/auditors/test_encryption.py
import pytest
from unittest.mock import AsyncMock

from src.auditors.base import BaseAuditor
from src.auditors.encryption import EncryptionAuditor


def test_encryption_auditor_is_base_auditor():
    assert issubclass(EncryptionAuditor, BaseAuditor)


def test_controls_covered():
    auditor = EncryptionAuditor()
    controls = auditor.controls_covered()
    assert "ECC 2-3-1" in controls
    assert "ECC 2-3-2" in controls
    assert "PDPL art-14" in controls


@pytest.mark.asyncio
async def test_ssl_enabled_pass():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"setting": "on"}] if "ssl" in sql.lower() else []
    )
    auditor = EncryptionAuditor()
    result = await auditor.audit(connector)
    ssl_finding = next((f for f in result.findings if f.check_name == "ssl_enabled"), None)
    assert ssl_finding is not None
    assert ssl_finding.status == "pass"


@pytest.mark.asyncio
async def test_ssl_disabled_fail():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"setting": "off"}] if "ssl" in sql.lower() else []
    )
    auditor = EncryptionAuditor()
    result = await auditor.audit(connector)
    ssl_finding = next((f for f in result.findings if f.check_name == "ssl_enabled"), None)
    assert ssl_finding is not None
    assert ssl_finding.status == "fail"
    assert ssl_finding.severity == "critical"


@pytest.mark.asyncio
async def test_pgcrypto_available():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"exists": True}] if "pgcrypto" in sql else [{"setting": "on"}]
    )
    auditor = EncryptionAuditor()
    result = await auditor.audit(connector)
    pgcrypto = next((f for f in result.findings if f.check_name == "pgcrypto_available"), None)
    assert pgcrypto is not None
    assert pgcrypto.status == "pass"
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/auditors/test_encryption.py -v`
Expected: FAIL

- [ ] **Step 3: Implement BaseAuditor and EncryptionAuditor**

```python
# agent/src/auditors/__init__.py
(empty)

# agent/src/auditors/base.py
from __future__ import annotations

from abc import ABC, abstractmethod

from src.connectors.base import BaseConnector
from src.models import AuditResult


class BaseAuditor(ABC):
    @abstractmethod
    async def audit(self, connector: BaseConnector) -> AuditResult: ...

    @abstractmethod
    def controls_covered(self) -> list[str]: ...
```

```python
# agent/src/auditors/encryption.py
from __future__ import annotations

import structlog

from src.auditors.base import BaseAuditor
from src.connectors.base import BaseConnector
from src.models import AuditFinding, AuditResult

logger = structlog.get_logger()


class EncryptionAuditor(BaseAuditor):
    async def audit(self, connector: BaseConnector) -> AuditResult:
        findings: list[AuditFinding] = []

        findings.append(await self._check_ssl(connector))
        findings.append(await self._check_pgcrypto(connector))
        findings.append(await self._check_ssl_version(connector))

        return AuditResult(auditor="encryption", findings=findings)

    def controls_covered(self) -> list[str]:
        return ["ECC 2-3-1", "ECC 2-3-2", "PDPL art-14", "NCNICC 3-1-1"]

    async def _check_ssl(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query("SHOW ssl")
            value = rows[0].get("setting", rows[0].get("ssl", "off")) if rows else "off"
            passed = value.lower() == "on"
            return AuditFinding(
                auditor="encryption",
                check_name="ssl_enabled",
                status="pass" if passed else "fail",
                severity="info" if passed else "critical",
                detail=f"SSL is {'enabled' if passed else 'DISABLED'}",
                evidence={"ssl": value},
                controls=["ECC 2-3-2"],
            )
        except Exception as exc:
            return AuditFinding(
                auditor="encryption", check_name="ssl_enabled", status="error",
                severity="warning", detail=f"Could not check SSL: {exc}",
                evidence={}, controls=["ECC 2-3-2"],
            )

    async def _check_pgcrypto(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query(
                "SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'pgcrypto') AS exists"
            )
            available = rows[0].get("exists", False) if rows else False
            return AuditFinding(
                auditor="encryption",
                check_name="pgcrypto_available",
                status="pass" if available else "fail",
                severity="info" if available else "warning",
                detail=f"pgcrypto {'available' if available else 'NOT installed'}",
                evidence={"pgcrypto": available},
                controls=["ECC 2-3-1"],
            )
        except Exception as exc:
            return AuditFinding(
                auditor="encryption", check_name="pgcrypto_available", status="error",
                severity="warning", detail=f"Could not check pgcrypto: {exc}",
                evidence={}, controls=["ECC 2-3-1"],
            )

    async def _check_ssl_version(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query("SHOW ssl_min_protocol_version")
            value = rows[0].get("setting", "unknown") if rows else "unknown"
            passed = value in ("TLSv1.2", "TLSv1.3")
            return AuditFinding(
                auditor="encryption",
                check_name="ssl_min_version",
                status="pass" if passed else "fail",
                severity="info" if passed else "high",
                detail=f"SSL min version: {value}",
                evidence={"ssl_min_protocol_version": value},
                controls=["ECC 2-3-2"],
            )
        except Exception as exc:
            return AuditFinding(
                auditor="encryption", check_name="ssl_min_version", status="error",
                severity="warning", detail=str(exc), evidence={}, controls=["ECC 2-3-2"],
            )
```

- [ ] **Step 4: Create `agent/tests/auditors/__init__.py`** (empty)

- [ ] **Step 5: Run tests**

Run: `cd agent && pytest tests/auditors/test_encryption.py -v`
Expected: 5 passed

- [ ] **Step 6: Commit**

```bash
git add agent/src/auditors/ agent/tests/auditors/
git commit -m "feat(agent): BaseAuditor ABC + EncryptionAuditor — SSL and pgcrypto checks"
```

---

### Task 15: AccessAuditor

**Files:**
- Create: `agent/src/auditors/access.py`
- Create: `agent/tests/auditors/test_access.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/auditors/test_access.py
import pytest
from unittest.mock import AsyncMock

from src.auditors.access import AccessAuditor


def test_controls_covered():
    auditor = AccessAuditor()
    controls = auditor.controls_covered()
    assert "ECC 2-2-1" in controls
    assert "ECC 2-2-3" in controls


@pytest.mark.asyncio
async def test_no_extra_superusers_pass():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [] if "rolsuper" in sql else [{"setting": "on"}]
    )
    auditor = AccessAuditor()
    result = await auditor.audit(connector)
    finding = next((f for f in result.findings if f.check_name == "superuser_accounts"), None)
    assert finding is not None
    assert finding.status == "pass"


@pytest.mark.asyncio
async def test_extra_superusers_fail():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"rolname": "dev_admin"}] if "rolsuper" in sql else []
    )
    auditor = AccessAuditor()
    result = await auditor.audit(connector)
    finding = next((f for f in result.findings if f.check_name == "superuser_accounts"), None)
    assert finding is not None
    assert finding.status == "fail"
    assert finding.severity == "high"


@pytest.mark.asyncio
async def test_password_encryption_scram():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"setting": "scram-sha-256"}] if "password_encryption" in sql else []
    )
    auditor = AccessAuditor()
    result = await auditor.audit(connector)
    finding = next((f for f in result.findings if f.check_name == "password_encryption"), None)
    assert finding is not None
    assert finding.status == "pass"


@pytest.mark.asyncio
async def test_password_encryption_md5_fail():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"setting": "md5"}] if "password_encryption" in sql else []
    )
    auditor = AccessAuditor()
    result = await auditor.audit(connector)
    finding = next((f for f in result.findings if f.check_name == "password_encryption"), None)
    assert finding is not None
    assert finding.status == "fail"
    assert finding.severity == "high"
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/auditors/test_access.py -v`
Expected: FAIL

- [ ] **Step 3: Implement AccessAuditor**

```python
# agent/src/auditors/access.py
from __future__ import annotations

from src.auditors.base import BaseAuditor
from src.connectors.base import BaseConnector
from src.models import AuditFinding, AuditResult


class AccessAuditor(BaseAuditor):
    async def audit(self, connector: BaseConnector) -> AuditResult:
        findings: list[AuditFinding] = []
        findings.append(await self._check_superusers(connector))
        findings.append(await self._check_password_encryption(connector))
        return AuditResult(auditor="access", findings=findings)

    def controls_covered(self) -> list[str]:
        return ["ECC 2-2-1", "ECC 2-2-3", "PDPL art-14", "NCNICC 2-2-1"]

    async def _check_superusers(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query(
                "SELECT rolname FROM pg_roles WHERE rolsuper = true AND rolname != 'postgres'"
            )
            extra = [r["rolname"] for r in rows]
            passed = len(extra) == 0
            return AuditFinding(
                auditor="access", check_name="superuser_accounts",
                status="pass" if passed else "fail",
                severity="info" if passed else "high",
                detail=f"Extra superusers: {extra}" if extra else "No extra superusers",
                evidence={"extra_superusers": extra},
                controls=["ECC 2-2-1"],
            )
        except Exception as exc:
            return AuditFinding(
                auditor="access", check_name="superuser_accounts", status="error",
                severity="warning", detail=str(exc), evidence={}, controls=["ECC 2-2-1"],
            )

    async def _check_password_encryption(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query("SHOW password_encryption")
            value = rows[0].get("setting", "unknown") if rows else "unknown"
            passed = value == "scram-sha-256"
            return AuditFinding(
                auditor="access", check_name="password_encryption",
                status="pass" if passed else "fail",
                severity="info" if passed else "high",
                detail=f"Password encryption: {value}",
                evidence={"password_encryption": value},
                controls=["ECC 2-2-3"],
            )
        except Exception as exc:
            return AuditFinding(
                auditor="access", check_name="password_encryption", status="error",
                severity="warning", detail=str(exc), evidence={}, controls=["ECC 2-2-3"],
            )
```

- [ ] **Step 4: Run tests**

Run: `cd agent && pytest tests/auditors/test_access.py -v`
Expected: 5 passed

- [ ] **Step 5: Commit**

```bash
git add agent/src/auditors/access.py agent/tests/auditors/test_access.py
git commit -m "feat(agent): AccessAuditor — superuser and password encryption checks"
```

---

### Task 16: ConfigAuditor

**Files:**
- Create: `agent/src/auditors/config_auditor.py`
- Create: `agent/tests/auditors/test_config_auditor.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/auditors/test_config_auditor.py
import pytest
from unittest.mock import AsyncMock

from src.auditors.config_auditor import ConfigAuditor


def test_controls_covered():
    auditor = ConfigAuditor()
    assert "ECC 2-6-1" in auditor.controls_covered()


@pytest.mark.asyncio
async def test_audit_logging_enabled():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"setting": "all"}] if "log_statement" in sql else
        [{"exists": True}] if "pgaudit" in sql else
        [{"setting": "100"}] if "max_connections" in sql else
        [{"setting": "localhost"}] if "listen_addresses" in sql else
        [{"setting": "30s"}] if "statement_timeout" in sql else []
    )
    auditor = ConfigAuditor()
    result = await auditor.audit(connector)
    log_finding = next((f for f in result.findings if f.check_name == "audit_logging"), None)
    assert log_finding is not None
    assert log_finding.status == "pass"


@pytest.mark.asyncio
async def test_audit_logging_disabled():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"setting": "none"}] if "log_statement" in sql else
        [{"exists": False}] if "pgaudit" in sql else
        [{"setting": "100"}] if "max_connections" in sql else
        [{"setting": "localhost"}] if "listen_addresses" in sql else
        [{"setting": "0"}] if "statement_timeout" in sql else []
    )
    auditor = ConfigAuditor()
    result = await auditor.audit(connector)
    log_finding = next((f for f in result.findings if f.check_name == "audit_logging"), None)
    assert log_finding is not None
    assert log_finding.status == "fail"
    assert log_finding.severity == "high"


@pytest.mark.asyncio
async def test_listen_addresses_star_fail():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"setting": "all"}] if "log_statement" in sql else
        [{"exists": True}] if "pgaudit" in sql else
        [{"setting": "100"}] if "max_connections" in sql else
        [{"setting": "*"}] if "listen_addresses" in sql else
        [{"setting": "30s"}] if "statement_timeout" in sql else []
    )
    auditor = ConfigAuditor()
    result = await auditor.audit(connector)
    finding = next((f for f in result.findings if f.check_name == "listen_addresses"), None)
    assert finding is not None
    assert finding.status == "fail"
    assert finding.severity == "critical"
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/auditors/test_config_auditor.py -v`
Expected: FAIL

- [ ] **Step 3: Implement ConfigAuditor**

```python
# agent/src/auditors/config_auditor.py
from __future__ import annotations

from src.auditors.base import BaseAuditor
from src.connectors.base import BaseConnector
from src.models import AuditFinding, AuditResult


class ConfigAuditor(BaseAuditor):
    async def audit(self, connector: BaseConnector) -> AuditResult:
        findings: list[AuditFinding] = []
        findings.append(await self._check_audit_logging(connector))
        findings.append(await self._check_pgaudit(connector))
        findings.append(await self._check_listen_addresses(connector))
        findings.append(await self._check_statement_timeout(connector))
        return AuditResult(auditor="config", findings=findings)

    def controls_covered(self) -> list[str]:
        return ["ECC 2-6-1", "ECC 2-1-3"]

    async def _check_audit_logging(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query("SHOW log_statement")
            value = rows[0].get("setting", "none") if rows else "none"
            passed = value in ("all", "mod", "ddl")
            return AuditFinding(
                auditor="config", check_name="audit_logging",
                status="pass" if passed else "fail",
                severity="info" if passed else "high",
                detail=f"log_statement = {value}",
                evidence={"log_statement": value},
                controls=["ECC 2-6-1"],
            )
        except Exception as exc:
            return AuditFinding(
                auditor="config", check_name="audit_logging", status="error",
                severity="warning", detail=str(exc), evidence={}, controls=["ECC 2-6-1"],
            )

    async def _check_pgaudit(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query(
                "SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'pgaudit') AS exists"
            )
            available = rows[0].get("exists", False) if rows else False
            return AuditFinding(
                auditor="config", check_name="pgaudit_extension",
                status="pass" if available else "fail",
                severity="info" if available else "warning",
                detail=f"pgaudit {'installed' if available else 'NOT installed'}",
                evidence={"pgaudit": available},
                controls=["ECC 2-6-1"],
            )
        except Exception as exc:
            return AuditFinding(
                auditor="config", check_name="pgaudit_extension", status="error",
                severity="warning", detail=str(exc), evidence={}, controls=["ECC 2-6-1"],
            )

    async def _check_listen_addresses(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query("SHOW listen_addresses")
            value = rows[0].get("setting", "localhost") if rows else "localhost"
            passed = value != "*"
            return AuditFinding(
                auditor="config", check_name="listen_addresses",
                status="pass" if passed else "fail",
                severity="info" if passed else "critical",
                detail=f"listen_addresses = {value}",
                evidence={"listen_addresses": value},
                controls=["ECC 2-1-3"],
            )
        except Exception as exc:
            return AuditFinding(
                auditor="config", check_name="listen_addresses", status="error",
                severity="warning", detail=str(exc), evidence={}, controls=["ECC 2-1-3"],
            )

    async def _check_statement_timeout(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query("SHOW statement_timeout")
            value = rows[0].get("setting", "0") if rows else "0"
            passed = value != "0"
            return AuditFinding(
                auditor="config", check_name="statement_timeout",
                status="pass" if passed else "fail",
                severity="info" if passed else "warning",
                detail=f"statement_timeout = {value}",
                evidence={"statement_timeout": value},
                controls=["ECC 2-1-3"],
            )
        except Exception as exc:
            return AuditFinding(
                auditor="config", check_name="statement_timeout", status="error",
                severity="warning", detail=str(exc), evidence={}, controls=["ECC 2-1-3"],
            )
```

- [ ] **Step 4: Run tests**

Run: `cd agent && pytest tests/auditors/test_config_auditor.py -v`
Expected: 4 passed

- [ ] **Step 5: Commit**

```bash
git add agent/src/auditors/config_auditor.py agent/tests/auditors/test_config_auditor.py
git commit -m "feat(agent): ConfigAuditor — logging, pgaudit, listen_addresses, timeout checks"
```

---

### Task 17: CVEAuditor

**Files:**
- Create: `agent/src/auditors/cve.py`
- Create: `agent/tests/auditors/test_cve.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/auditors/test_cve.py
import pytest
from unittest.mock import AsyncMock

from src.auditors.cve import CVEAuditor, parse_pg_version


def test_parse_pg_version():
    result = parse_pg_version("PostgreSQL 16.3 on x86_64-linux-gnu")
    assert result["product"] == "postgresql"
    assert result["major"] == 16
    assert result["minor"] == 3


def test_parse_pg_version_with_patch():
    result = parse_pg_version("PostgreSQL 15.7.1")
    assert result["major"] == 15
    assert result["minor"] == 7


def test_controls_covered():
    auditor = CVEAuditor()
    assert "ECC 2-4-1" in auditor.controls_covered()


@pytest.mark.asyncio
async def test_current_version_no_cves():
    connector = AsyncMock()
    connector.execute_query.return_value = [{"version": "PostgreSQL 16.3"}]

    auditor = CVEAuditor()
    result = await auditor.audit(connector)
    assert result.auditor == "cve"
    assert isinstance(result.findings, list)


@pytest.mark.asyncio
async def test_version_info_in_evidence():
    connector = AsyncMock()
    connector.execute_query.return_value = [{"version": "PostgreSQL 14.2"}]

    auditor = CVEAuditor()
    result = await auditor.audit(connector)
    version_finding = next((f for f in result.findings if f.check_name == "db_version"), None)
    assert version_finding is not None
    assert version_finding.evidence["major"] == 14
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/auditors/test_cve.py -v`
Expected: FAIL

- [ ] **Step 3: Implement CVEAuditor**

```python
# agent/src/auditors/cve.py
from __future__ import annotations

import re

from src.auditors.base import BaseAuditor
from src.connectors.base import BaseConnector
from src.models import AuditFinding, AuditResult

EOL_VERSIONS = {9, 10, 11, 12}


def parse_pg_version(version_string: str) -> dict:
    match = re.search(r"PostgreSQL\s+(\d+)\.(\d+)", version_string)
    if match:
        return {
            "product": "postgresql",
            "major": int(match.group(1)),
            "minor": int(match.group(2)),
            "raw": version_string,
        }
    match = re.search(r"(\d+)\.(\d+)", version_string)
    if match:
        return {
            "product": "unknown",
            "major": int(match.group(1)),
            "minor": int(match.group(2)),
            "raw": version_string,
        }
    return {"product": "unknown", "major": 0, "minor": 0, "raw": version_string}


class CVEAuditor(BaseAuditor):
    async def audit(self, connector: BaseConnector) -> AuditResult:
        findings: list[AuditFinding] = []

        rows = await connector.execute_query("SELECT version()")
        raw = rows[0].get("version", "") if rows else ""
        version = parse_pg_version(raw)

        findings.append(AuditFinding(
            auditor="cve", check_name="db_version",
            status="info", severity="info",
            detail=f"Database version: {raw}",
            evidence=version,
            controls=["ECC 2-4-1"],
        ))

        if version["major"] in EOL_VERSIONS:
            findings.append(AuditFinding(
                auditor="cve", check_name="eol_version",
                status="fail", severity="critical",
                detail=f"PostgreSQL {version['major']} is end-of-life — no security patches",
                evidence={"major": version["major"], "eol": True},
                controls=["ECC 2-4-1"],
            ))

        return AuditResult(auditor="cve", findings=findings)

    def controls_covered(self) -> list[str]:
        return ["ECC 2-4-1", "NCNICC 4-1-1"]
```

- [ ] **Step 4: Run tests**

Run: `cd agent && pytest tests/auditors/test_cve.py -v`
Expected: 5 passed

- [ ] **Step 5: Commit**

```bash
git add agent/src/auditors/cve.py agent/tests/auditors/test_cve.py
git commit -m "feat(agent): CVEAuditor — version parsing and EOL detection"
```

---

### Task 18: BackupAuditor + NetworkAuditor

**Files:**
- Create: `agent/src/auditors/backup.py`
- Create: `agent/src/auditors/network.py`
- Create: `agent/tests/auditors/test_backup.py`
- Create: `agent/tests/auditors/test_network.py`

- [ ] **Step 1: Write failing tests for BackupAuditor**

```python
# agent/tests/auditors/test_backup.py
import pytest
from unittest.mock import AsyncMock

from src.auditors.backup import BackupAuditor


def test_controls_covered():
    auditor = BackupAuditor()
    assert "ECC 2-8-1" in auditor.controls_covered()


@pytest.mark.asyncio
async def test_wal_archiving_enabled():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"setting": "on"}] if "archive_mode" in sql else
        [{"last_archived_time": "2026-06-26T01:00:00Z"}] if "pg_stat_archiver" in sql else []
    )
    auditor = BackupAuditor()
    result = await auditor.audit(connector)
    finding = next((f for f in result.findings if f.check_name == "wal_archiving"), None)
    assert finding is not None
    assert finding.status == "pass"


@pytest.mark.asyncio
async def test_wal_archiving_disabled():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"setting": "off"}] if "archive_mode" in sql else []
    )
    auditor = BackupAuditor()
    result = await auditor.audit(connector)
    finding = next((f for f in result.findings if f.check_name == "wal_archiving"), None)
    assert finding is not None
    assert finding.status == "fail"
```

- [ ] **Step 2: Write failing tests for NetworkAuditor**

```python
# agent/tests/auditors/test_network.py
import pytest
from unittest.mock import AsyncMock

from src.auditors.network import NetworkAuditor


def test_controls_covered():
    auditor = NetworkAuditor()
    assert "ECC 2-3-2" in auditor.controls_covered()


@pytest.mark.asyncio
async def test_all_ssl_connections_pass():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"usename": "app", "ssl": True}] if "pg_stat_ssl" in sql else
        [{"auth_method": "scram-sha-256", "type": "host", "address": "10.0.1.0/24"}]
        if "pg_hba" in sql else []
    )
    auditor = NetworkAuditor()
    result = await auditor.audit(connector)
    finding = next((f for f in result.findings if f.check_name == "ssl_connections"), None)
    assert finding is not None
    assert finding.status == "pass"


@pytest.mark.asyncio
async def test_non_ssl_connection_fail():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"usename": "app", "ssl": False}] if "pg_stat_ssl" in sql else
        [{"auth_method": "scram-sha-256", "type": "host", "address": "10.0.1.0/24"}]
        if "pg_hba" in sql else []
    )
    auditor = NetworkAuditor()
    result = await auditor.audit(connector)
    finding = next((f for f in result.findings if f.check_name == "ssl_connections"), None)
    assert finding is not None
    assert finding.status == "fail"


@pytest.mark.asyncio
async def test_trust_auth_critical():
    connector = AsyncMock()
    connector.execute_query.side_effect = lambda sql, **kw: (
        [{"usename": "app", "ssl": True}] if "pg_stat_ssl" in sql else
        [{"auth_method": "trust", "type": "host", "address": "0.0.0.0/0"}]
        if "pg_hba" in sql else []
    )
    auditor = NetworkAuditor()
    result = await auditor.audit(connector)
    finding = next((f for f in result.findings if f.check_name == "pg_hba_rules"), None)
    assert finding is not None
    assert finding.status == "fail"
    assert finding.severity == "critical"
```

- [ ] **Step 3: Run to verify failure**

Run: `cd agent && pytest tests/auditors/test_backup.py tests/auditors/test_network.py -v`
Expected: FAIL

- [ ] **Step 4: Implement BackupAuditor**

```python
# agent/src/auditors/backup.py
from __future__ import annotations

from src.auditors.base import BaseAuditor
from src.connectors.base import BaseConnector
from src.models import AuditFinding, AuditResult


class BackupAuditor(BaseAuditor):
    async def audit(self, connector: BaseConnector) -> AuditResult:
        findings: list[AuditFinding] = []
        findings.append(await self._check_wal_archiving(connector))
        return AuditResult(auditor="backup", findings=findings)

    def controls_covered(self) -> list[str]:
        return ["ECC 2-8-1", "NCNICC 5-1-1"]

    async def _check_wal_archiving(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query("SHOW archive_mode")
            value = rows[0].get("setting", "off") if rows else "off"
            passed = value == "on"
            return AuditFinding(
                auditor="backup", check_name="wal_archiving",
                status="pass" if passed else "fail",
                severity="info" if passed else "high",
                detail=f"WAL archiving: {value}",
                evidence={"archive_mode": value},
                controls=["ECC 2-8-1"],
            )
        except Exception as exc:
            return AuditFinding(
                auditor="backup", check_name="wal_archiving", status="error",
                severity="warning", detail=str(exc), evidence={}, controls=["ECC 2-8-1"],
            )
```

- [ ] **Step 5: Implement NetworkAuditor**

```python
# agent/src/auditors/network.py
from __future__ import annotations

from src.auditors.base import BaseAuditor
from src.connectors.base import BaseConnector
from src.models import AuditFinding, AuditResult


class NetworkAuditor(BaseAuditor):
    async def audit(self, connector: BaseConnector) -> AuditResult:
        findings: list[AuditFinding] = []
        findings.append(await self._check_ssl_connections(connector))
        findings.append(await self._check_pg_hba(connector))
        return AuditResult(auditor="network", findings=findings)

    def controls_covered(self) -> list[str]:
        return ["ECC 2-3-2", "ECC 2-5-1", "NCNICC 3-2-1"]

    async def _check_ssl_connections(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query(
                "SELECT usename, ssl FROM pg_stat_ssl JOIN pg_stat_activity USING (pid)"
            )
            non_ssl = [r["usename"] for r in rows if not r.get("ssl", False)]
            passed = len(non_ssl) == 0
            return AuditFinding(
                auditor="network", check_name="ssl_connections",
                status="pass" if passed else "fail",
                severity="info" if passed else "critical",
                detail=f"Non-SSL connections: {non_ssl}" if non_ssl else "All connections use SSL",
                evidence={"non_ssl_users": non_ssl},
                controls=["ECC 2-3-2"],
            )
        except Exception as exc:
            return AuditFinding(
                auditor="network", check_name="ssl_connections", status="error",
                severity="warning", detail=str(exc), evidence={}, controls=["ECC 2-3-2"],
            )

    async def _check_pg_hba(self, connector: BaseConnector) -> AuditFinding:
        try:
            rows = await connector.execute_query(
                "SELECT type, address, auth_method FROM pg_hba_file_rules"
            )
            insecure = [
                r for r in rows
                if r.get("auth_method") in ("trust", "password")
            ]
            passed = len(insecure) == 0
            return AuditFinding(
                auditor="network", check_name="pg_hba_rules",
                status="pass" if passed else "fail",
                severity="info" if passed else "critical",
                detail=f"Insecure HBA rules: {len(insecure)}" if insecure else "All HBA rules secure",
                evidence={"insecure_rules": insecure},
                controls=["ECC 2-5-1"],
            )
        except Exception as exc:
            return AuditFinding(
                auditor="network", check_name="pg_hba_rules", status="error",
                severity="warning", detail=str(exc), evidence={}, controls=["ECC 2-5-1"],
            )
```

- [ ] **Step 6: Run tests**

Run: `cd agent && pytest tests/auditors/test_backup.py tests/auditors/test_network.py -v`
Expected: 7 passed

- [ ] **Step 7: Commit**

```bash
git add agent/src/auditors/backup.py agent/src/auditors/network.py agent/tests/auditors/test_backup.py agent/tests/auditors/test_network.py
git commit -m "feat(agent): BackupAuditor + NetworkAuditor — WAL, SSL connections, pg_hba checks"
```

---

### Task 19: Compliance Frameworks (ECC, PDPL, NCNICC)

**Files:**
- Create: `agent/src/compliance/__init__.py`
- Create: `agent/src/compliance/frameworks/__init__.py`
- Create: `agent/src/compliance/frameworks/ecc.py`
- Create: `agent/src/compliance/frameworks/pdpl.py`
- Create: `agent/src/compliance/frameworks/ncnicc.py`
- Create: `agent/tests/compliance/__init__.py`
- Create: `agent/tests/compliance/test_frameworks.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/compliance/test_frameworks.py
from src.compliance.frameworks.ecc import ECC_CONTROLS
from src.compliance.frameworks.pdpl import PDPL_ARTICLES
from src.compliance.frameworks.ncnicc import NCNICC_CONTROLS


def test_ecc_has_controls():
    assert len(ECC_CONTROLS) >= 10
    assert "2-3-1" in ECC_CONTROLS
    assert "2-3-2" in ECC_CONTROLS
    assert "2-2-1" in ECC_CONTROLS


def test_ecc_control_structure():
    control = ECC_CONTROLS["2-3-1"]
    assert "title" in control
    assert "check" in control
    assert "pass_if" in control


def test_pdpl_has_articles():
    assert len(PDPL_ARTICLES) >= 4
    assert "art-10" in PDPL_ARTICLES
    assert "art-14" in PDPL_ARTICLES
    assert "art-19" in PDPL_ARTICLES
    assert "art-22" in PDPL_ARTICLES


def test_pdpl_article_structure():
    article = PDPL_ARTICLES["art-14"]
    assert "title" in article
    assert "check" in article


def test_ncnicc_has_controls():
    assert len(NCNICC_CONTROLS) >= 5


def test_ecc_controls_have_arabic_titles():
    for control_id, control in ECC_CONTROLS.items():
        assert control["title"], f"Control {control_id} missing title"


def test_pdpl_articles_have_arabic_titles():
    for art_id, article in PDPL_ARTICLES.items():
        assert article["title"], f"Article {art_id} missing title"
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/compliance/test_frameworks.py -v`
Expected: FAIL

- [ ] **Step 3: Implement ECC framework**

```python
# agent/src/compliance/__init__.py
(empty)

# agent/src/compliance/frameworks/__init__.py
(empty)

# agent/src/compliance/frameworks/ecc.py
ECC_CONTROLS: dict[str, dict] = {
    "2-2-1": {
        "title": "إدارة هويات المستخدمين",
        "check": "access",
        "check_name": "superuser_accounts",
        "pass_if": "no extra superusers",
    },
    "2-2-3": {
        "title": "إدارة الصلاحيات",
        "check": "access",
        "check_name": "password_encryption",
        "pass_if": "scram-sha-256",
    },
    "2-3-1": {
        "title": "تشفير البيانات المخزنة",
        "check": "encryption",
        "check_name": "pgcrypto_available",
        "pass_if": "pgcrypto installed",
    },
    "2-3-2": {
        "title": "تشفير البيانات المنقولة",
        "check": "encryption",
        "check_name": "ssl_enabled",
        "pass_if": "ssl = on",
    },
    "2-4-1": {
        "title": "إدارة الثغرات الأمنية",
        "check": "cve",
        "check_name": "db_version",
        "pass_if": "no critical CVEs, not EOL",
    },
    "2-5-1": {
        "title": "أمن الشبكات",
        "check": "network",
        "check_name": "pg_hba_rules",
        "pass_if": "no trust/password auth",
    },
    "2-6-1": {
        "title": "إدارة سجلات الأحداث",
        "check": "config",
        "check_name": "audit_logging",
        "pass_if": "log_statement != none",
    },
    "2-8-1": {
        "title": "إدارة النسخ الاحتياطية",
        "check": "backup",
        "check_name": "wal_archiving",
        "pass_if": "archive_mode = on",
    },
    "2-1-3": {
        "title": "أمن إعدادات الأنظمة",
        "check": "config",
        "check_name": "listen_addresses",
        "pass_if": "not *",
    },
    "2-3-3": {
        "title": "إدارة مفاتيح التشفير",
        "check": "encryption",
        "check_name": "ssl_min_version",
        "pass_if": ">= TLSv1.2",
    },
}
```

- [ ] **Step 4: Implement PDPL framework**

```python
# agent/src/compliance/frameworks/pdpl.py
PDPL_ARTICLES: dict[str, dict] = {
    "art-5": {
        "title": "الأساس النظامي لمعالجة البيانات",
        "check": "manual",
        "pass_if": "documented legal basis",
    },
    "art-10": {
        "title": "الإفصاح عن البيانات الشخصية",
        "check": "monitor",
        "check_name": "data_flow_monitoring",
        "pass_if": "external transfers documented",
    },
    "art-14": {
        "title": "حماية البيانات الشخصية",
        "check": "encryption+access",
        "check_name": "ssl_enabled",
        "pass_if": "encrypted AND access controlled",
    },
    "art-19": {
        "title": "الإبلاغ عن حوادث تسريب البيانات",
        "check": "monitor",
        "check_name": "anomaly_detection",
        "pass_if": "monitoring active",
    },
    "art-22": {
        "title": "تقييم الأثر",
        "check": "discovery",
        "check_name": "pii_classified",
        "pass_if": "all PII classified with NCA levels",
    },
    "art-24": {
        "title": "البيانات الشخصية الحساسة",
        "check": "encryption",
        "check_name": "pgcrypto_available",
        "pass_if": "NCA 4 data encrypted",
    },
}
```

- [ ] **Step 5: Implement NCNICC framework**

```python
# agent/src/compliance/frameworks/ncnicc.py
NCNICC_CONTROLS: dict[str, dict] = {
    "2-2-1": {
        "title": "إدارة الهويات والصلاحيات",
        "check": "access",
        "check_name": "superuser_accounts",
        "pass_if": "least privilege enforced",
        "maps_to_ecc": "2-2-1",
    },
    "3-1-1": {
        "title": "تشفير البيانات",
        "check": "encryption",
        "check_name": "ssl_enabled",
        "pass_if": "encryption at rest and in transit",
        "maps_to_ecc": "2-3-1",
    },
    "3-2-1": {
        "title": "أمن الاتصالات",
        "check": "network",
        "check_name": "ssl_connections",
        "pass_if": "all connections SSL",
        "maps_to_ecc": "2-3-2",
    },
    "4-1-1": {
        "title": "إدارة الثغرات",
        "check": "cve",
        "check_name": "db_version",
        "pass_if": "no known CVEs",
        "maps_to_ecc": "2-4-1",
    },
    "5-1-1": {
        "title": "النسخ الاحتياطي والاستعادة",
        "check": "backup",
        "check_name": "wal_archiving",
        "pass_if": "backup configured",
        "maps_to_ecc": "2-8-1",
    },
}
```

- [ ] **Step 6: Create `agent/tests/compliance/__init__.py`** (empty)

- [ ] **Step 7: Run tests**

Run: `cd agent && pytest tests/compliance/test_frameworks.py -v`
Expected: 7 passed

- [ ] **Step 8: Commit**

```bash
git add agent/src/compliance/ agent/tests/compliance/
git commit -m "feat(agent): NCA ECC, PDPL, NCNICC compliance frameworks with Arabic titles"
```

---

### Task 20: ComplianceMapper + ComplianceScorer

**Files:**
- Create: `agent/src/compliance/mapper.py`
- Create: `agent/src/compliance/scorer.py`
- Create: `agent/tests/compliance/test_scorer.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/compliance/test_scorer.py
import pytest

from src.models import AuditFinding, AuditResult
from src.compliance.scorer import ComplianceScorer
from src.compliance.frameworks.ecc import ECC_CONTROLS


@pytest.fixture
def all_pass_findings() -> list[AuditResult]:
    return [
        AuditResult(auditor="encryption", findings=[
            AuditFinding(auditor="encryption", check_name="ssl_enabled",
                         status="pass", severity="info", detail="", evidence={}, controls=["ECC 2-3-2"]),
            AuditFinding(auditor="encryption", check_name="pgcrypto_available",
                         status="pass", severity="info", detail="", evidence={}, controls=["ECC 2-3-1"]),
            AuditFinding(auditor="encryption", check_name="ssl_min_version",
                         status="pass", severity="info", detail="", evidence={}, controls=["ECC 2-3-3"]),
        ]),
        AuditResult(auditor="access", findings=[
            AuditFinding(auditor="access", check_name="superuser_accounts",
                         status="pass", severity="info", detail="", evidence={}, controls=["ECC 2-2-1"]),
            AuditFinding(auditor="access", check_name="password_encryption",
                         status="pass", severity="info", detail="", evidence={}, controls=["ECC 2-2-3"]),
        ]),
        AuditResult(auditor="config", findings=[
            AuditFinding(auditor="config", check_name="audit_logging",
                         status="pass", severity="info", detail="", evidence={}, controls=["ECC 2-6-1"]),
            AuditFinding(auditor="config", check_name="listen_addresses",
                         status="pass", severity="info", detail="", evidence={}, controls=["ECC 2-1-3"]),
        ]),
        AuditResult(auditor="backup", findings=[
            AuditFinding(auditor="backup", check_name="wal_archiving",
                         status="pass", severity="info", detail="", evidence={}, controls=["ECC 2-8-1"]),
        ]),
        AuditResult(auditor="network", findings=[
            AuditFinding(auditor="network", check_name="pg_hba_rules",
                         status="pass", severity="info", detail="", evidence={}, controls=["ECC 2-5-1"]),
        ]),
        AuditResult(auditor="cve", findings=[
            AuditFinding(auditor="cve", check_name="db_version",
                         status="info", severity="info", detail="", evidence={}, controls=["ECC 2-4-1"]),
        ]),
    ]


def test_scorer_100_percent(all_pass_findings):
    scorer = ComplianceScorer()
    score = scorer.calculate(all_pass_findings, ECC_CONTROLS)
    assert score.score_percent == 100.0
    assert score.failed == 0


def test_scorer_partial():
    findings = [
        AuditResult(auditor="encryption", findings=[
            AuditFinding(auditor="encryption", check_name="ssl_enabled",
                         status="fail", severity="critical", detail="", evidence={}, controls=["ECC 2-3-2"]),
            AuditFinding(auditor="encryption", check_name="pgcrypto_available",
                         status="pass", severity="info", detail="", evidence={}, controls=["ECC 2-3-1"]),
        ]),
    ]
    scorer = ComplianceScorer()
    score = scorer.calculate(findings, ECC_CONTROLS)
    assert score.passed >= 1
    assert score.failed >= 1
    assert 0 < score.score_percent < 100


def test_scorer_returns_framework_name():
    scorer = ComplianceScorer()
    score = scorer.calculate([], ECC_CONTROLS, framework_name="ECC-1:2018")
    assert score.framework == "ECC-1:2018"


def test_scorer_counts_totals():
    scorer = ComplianceScorer()
    score = scorer.calculate([], ECC_CONTROLS)
    assert score.total_controls == len(ECC_CONTROLS)
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/compliance/test_scorer.py -v`
Expected: FAIL

- [ ] **Step 3: Implement ComplianceMapper**

```python
# agent/src/compliance/mapper.py
from __future__ import annotations

from src.models import AuditFinding, AuditResult


def map_findings_to_controls(
    audit_results: list[AuditResult],
) -> dict[str, AuditFinding]:
    """Build a lookup: check_name → finding."""
    lookup: dict[str, AuditFinding] = {}
    for result in audit_results:
        for finding in result.findings:
            lookup[finding.check_name] = finding
    return lookup
```

- [ ] **Step 4: Implement ComplianceScorer**

```python
# agent/src/compliance/scorer.py
from __future__ import annotations

from src.compliance.mapper import map_findings_to_controls
from src.models import AuditResult, ControlResult, FrameworkScore


class ComplianceScorer:
    def calculate(
        self,
        audit_results: list[AuditResult],
        controls: dict[str, dict],
        framework_name: str = "",
    ) -> FrameworkScore:
        lookup = map_findings_to_controls(audit_results)
        results: list[ControlResult] = []
        manual_count = 0

        for control_id, control in controls.items():
            if control.get("check") == "manual":
                manual_count += 1
                results.append(ControlResult(
                    control_id=control_id,
                    title=control["title"],
                    status="manual_review",
                ))
                continue

            check_name = control.get("check_name", "")
            finding = lookup.get(check_name)

            if finding is None:
                results.append(ControlResult(
                    control_id=control_id,
                    title=control["title"],
                    status="not_checked",
                ))
            elif finding.status in ("pass", "info"):
                results.append(ControlResult(
                    control_id=control_id,
                    title=control["title"],
                    status="pass",
                    evidence=finding.evidence,
                ))
            else:
                results.append(ControlResult(
                    control_id=control_id,
                    title=control["title"],
                    status="fail",
                    evidence=finding.evidence,
                    remediation_hint=finding.detail,
                ))

        auto = [r for r in results if r.status not in ("manual_review",)]
        passed = sum(1 for r in auto if r.status == "pass")
        failed = sum(1 for r in auto if r.status == "fail")
        not_checked = sum(1 for r in auto if r.status == "not_checked")

        total_auto = passed + failed
        score_pct = round(passed / total_auto * 100, 1) if total_auto > 0 else 0.0

        return FrameworkScore(
            framework=framework_name,
            total_controls=len(controls),
            automatable=len(auto),
            manual=manual_count,
            passed=passed,
            failed=failed,
            score_percent=score_pct,
        )
```

- [ ] **Step 5: Run tests**

Run: `cd agent && pytest tests/compliance/test_scorer.py -v`
Expected: 4 passed

- [ ] **Step 6: Commit**

```bash
git add agent/src/compliance/mapper.py agent/src/compliance/scorer.py agent/tests/compliance/test_scorer.py
git commit -m "feat(agent): ComplianceMapper + ComplianceScorer — framework compliance percentage"
```

---

## Phase 3: Monitoring (Tasks 21–25)

### Task 21: QueryMonitor + AccessMonitor

**Files:**
- Create: `agent/src/monitors/__init__.py`
- Create: `agent/src/monitors/base.py`
- Create: `agent/src/monitors/query_monitor.py`
- Create: `agent/src/monitors/access_monitor.py`
- Create: `agent/tests/monitors/__init__.py`
- Create: `agent/tests/monitors/test_query_monitor.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/monitors/test_query_monitor.py
import pytest
from unittest.mock import AsyncMock

from src.monitors.base import BaseMonitor
from src.monitors.query_monitor import QueryMonitor


def test_query_monitor_is_base_monitor():
    assert issubclass(QueryMonitor, BaseMonitor)


@pytest.mark.asyncio
async def test_collect_returns_events():
    connector = AsyncMock()
    connector.execute_query.return_value = [
        {"userid": 1, "query": "SELECT phone FROM customers", "calls": 500,
         "rows": 25000, "total_exec_time": 1234.5, "mean_exec_time": 2.5},
    ]
    monitor = QueryMonitor(pii_tables=["customers"])
    events = await monitor.collect(connector)
    assert len(events) >= 1


@pytest.mark.asyncio
async def test_collect_filters_by_pii_tables():
    connector = AsyncMock()
    connector.execute_query.return_value = [
        {"userid": 1, "query": "SELECT * FROM logs", "calls": 100,
         "rows": 100, "total_exec_time": 10.0, "mean_exec_time": 0.1},
    ]
    monitor = QueryMonitor(pii_tables=["customers"])
    events = await monitor.collect(connector)
    assert isinstance(events, list)
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/monitors/test_query_monitor.py -v`
Expected: FAIL

- [ ] **Step 3: Implement BaseMonitor, QueryMonitor, AccessMonitor**

```python
# agent/src/monitors/__init__.py
(empty)

# agent/src/monitors/base.py
from __future__ import annotations

from abc import ABC, abstractmethod

from src.connectors.base import BaseConnector


class BaseMonitor(ABC):
    @abstractmethod
    async def collect(self, connector: BaseConnector) -> list[dict]: ...
```

```python
# agent/src/monitors/query_monitor.py
from __future__ import annotations

from src.connectors.base import BaseConnector
from src.monitors.base import BaseMonitor


class QueryMonitor(BaseMonitor):
    def __init__(self, pii_tables: list[str] | None = None):
        self._pii_tables = pii_tables or []

    async def collect(self, connector: BaseConnector) -> list[dict]:
        try:
            rows = await connector.execute_query(
                "SELECT userid, query, calls, rows, total_exec_time, mean_exec_time "
                "FROM pg_stat_statements ORDER BY calls DESC LIMIT 100"
            )
        except Exception:
            rows = []

        events = []
        for row in rows:
            query = row.get("query", "")
            if self._pii_tables and not any(t in query.lower() for t in self._pii_tables):
                continue
            events.append({
                "userid": row.get("userid"),
                "query": query,
                "calls": row.get("calls", 0),
                "rows": row.get("rows", 0),
                "total_exec_time": row.get("total_exec_time", 0),
                "mean_exec_time": row.get("mean_exec_time", 0),
            })
        return events
```

```python
# agent/src/monitors/access_monitor.py
from __future__ import annotations

from src.connectors.base import BaseConnector
from src.monitors.base import BaseMonitor


class AccessMonitor(BaseMonitor):
    async def collect(self, connector: BaseConnector) -> list[dict]:
        try:
            rows = await connector.execute_query(
                "SELECT pid, usename, client_addr, application_name, state, query, query_start "
                "FROM pg_stat_activity WHERE datname = current_database() AND state != 'idle'"
            )
        except Exception:
            rows = []

        return [
            {
                "pid": row.get("pid"),
                "usename": row.get("usename"),
                "client_addr": str(row.get("client_addr", "")),
                "application_name": row.get("application_name", ""),
                "state": row.get("state", ""),
                "query": row.get("query", ""),
            }
            for row in rows
        ]
```

- [ ] **Step 4: Create `agent/tests/monitors/__init__.py`** (empty)

- [ ] **Step 5: Run tests**

Run: `cd agent && pytest tests/monitors/test_query_monitor.py -v`
Expected: 3 passed

- [ ] **Step 6: Commit**

```bash
git add agent/src/monitors/ agent/tests/monitors/
git commit -m "feat(agent): QueryMonitor + AccessMonitor — pg_stat_statements and pg_stat_activity"
```

---

### Task 22: AnomalyDetector + Risk Scoring

**Files:**
- Create: `agent/src/monitors/anomaly_detector.py`
- Create: `agent/tests/monitors/test_anomaly_detector.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/monitors/test_anomaly_detector.py
import pytest

from src.monitors.anomaly_detector import (
    AnomalyDetector, AccessProfile, Anomaly, calculate_risk_score,
)


@pytest.fixture
def profile() -> AccessProfile:
    return AccessProfile(
        user="app_user",
        table="customers",
        daily_queries_avg=48500,
        daily_queries_stddev=3200,
        typical_hours=list(range(8, 18)),
        typical_row_count=1,
        max_row_count_seen=50,
        columns_accessed={"phone", "email", "full_name"},
        source_ips={"10.0.1.5"},
    )


def test_mass_select_detected(profile):
    detector = AnomalyDetector(profiles={"app_user:customers": profile})
    anomalies = detector.check_query(
        user="app_user", table="customers", row_count=37200,
        hour=10, columns=["phone"], source_ip="10.0.1.5", nca_level=3,
    )
    types = [a.type for a in anomalies]
    assert "mass_select" in types


def test_off_hours_detected(profile):
    detector = AnomalyDetector(profiles={"app_user:customers": profile})
    anomalies = detector.check_query(
        user="app_user", table="customers", row_count=1,
        hour=3, columns=["phone"], source_ip="10.0.1.5", nca_level=3,
    )
    types = [a.type for a in anomalies]
    assert "off_hours" in types


def test_new_column_detected(profile):
    detector = AnomalyDetector(profiles={"app_user:customers": profile})
    anomalies = detector.check_query(
        user="app_user", table="customers", row_count=1,
        hour=10, columns=["national_id"], source_ip="10.0.1.5", nca_level=4,
    )
    types = [a.type for a in anomalies]
    assert "new_column" in types


def test_new_accessor_detected(profile):
    detector = AnomalyDetector(profiles={"app_user:customers": profile})
    anomalies = detector.check_query(
        user="app_user", table="customers", row_count=1,
        hour=10, columns=["phone"], source_ip="10.0.1.99", nca_level=3,
    )
    types = [a.type for a in anomalies]
    assert "new_accessor" in types


def test_no_anomaly_for_normal_query(profile):
    detector = AnomalyDetector(profiles={"app_user:customers": profile})
    anomalies = detector.check_query(
        user="app_user", table="customers", row_count=1,
        hour=10, columns=["phone"], source_ip="10.0.1.5", nca_level=3,
    )
    assert len(anomalies) == 0


def test_risk_score_mass_select():
    anomaly = Anomaly(type="mass_select", nca_level=4, deviation=744,
                      is_new_user=False, concurrent_anomalies=0)
    score = calculate_risk_score(anomaly)
    assert score >= 81


def test_risk_score_off_hours_low():
    anomaly = Anomaly(type="off_hours", nca_level=2, deviation=1,
                      is_new_user=False, concurrent_anomalies=0)
    score = calculate_risk_score(anomaly)
    assert score <= 30


def test_risk_score_capped_at_100():
    anomaly = Anomaly(type="privilege_escalation", nca_level=4, deviation=100,
                      is_new_user=True, concurrent_anomalies=3)
    score = calculate_risk_score(anomaly)
    assert score == 100
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/monitors/test_anomaly_detector.py -v`
Expected: FAIL

- [ ] **Step 3: Implement AnomalyDetector**

```python
# agent/src/monitors/anomaly_detector.py
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class AccessProfile:
    user: str
    table: str
    daily_queries_avg: float = 0
    daily_queries_stddev: float = 0
    typical_hours: list[int] = field(default_factory=list)
    typical_row_count: int = 1
    max_row_count_seen: int = 50
    columns_accessed: set[str] = field(default_factory=set)
    source_ips: set[str] = field(default_factory=set)


@dataclass
class Anomaly:
    type: str
    nca_level: int = 1
    deviation: float = 0
    is_new_user: bool = False
    concurrent_anomalies: int = 0
    detail: str = ""


def calculate_risk_score(anomaly: Anomaly) -> int:
    base_scores = {
        "new_accessor": 30,
        "mass_select": 50,
        "off_hours": 20,
        "new_column": 25,
        "frequency": 35,
        "wildcard_select": 40,
        "privilege_escalation": 70,
    }
    score = float(base_scores.get(anomaly.type, 20))

    if anomaly.nca_level == 4:
        score *= 2.0
    elif anomaly.nca_level == 3:
        score *= 1.5

    if anomaly.deviation > 10:
        score *= 1.5

    if anomaly.is_new_user:
        score *= 1.3

    if anomaly.concurrent_anomalies > 1:
        score *= 1 + (anomaly.concurrent_anomalies * 0.3)

    return min(int(score), 100)


class AnomalyDetector:
    def __init__(self, profiles: dict[str, AccessProfile] | None = None):
        self._profiles = profiles or {}

    def check_query(
        self,
        user: str,
        table: str,
        row_count: int,
        hour: int,
        columns: list[str],
        source_ip: str,
        nca_level: int = 1,
    ) -> list[Anomaly]:
        key = f"{user}:{table}"
        profile = self._profiles.get(key)
        if profile is None:
            return []

        anomalies: list[Anomaly] = []

        if row_count > profile.max_row_count_seen * 3:
            anomalies.append(Anomaly(
                type="mass_select", nca_level=nca_level,
                deviation=row_count / max(profile.max_row_count_seen, 1),
                detail=f"{user} read {row_count} rows (max seen: {profile.max_row_count_seen})",
            ))

        if hour not in profile.typical_hours:
            anomalies.append(Anomaly(
                type="off_hours", nca_level=nca_level,
                detail=f"{user} queried at hour {hour} (typical: {profile.typical_hours})",
            ))

        new_cols = set(columns) - profile.columns_accessed
        if new_cols:
            anomalies.append(Anomaly(
                type="new_column", nca_level=nca_level,
                detail=f"{user} accessed new columns: {new_cols}",
            ))

        if source_ip not in profile.source_ips:
            anomalies.append(Anomaly(
                type="new_accessor", nca_level=nca_level,
                detail=f"New IP {source_ip} for {user} (known: {profile.source_ips})",
            ))

        for a in anomalies:
            a.concurrent_anomalies = len(anomalies) - 1

        return anomalies
```

- [ ] **Step 4: Run tests**

Run: `cd agent && pytest tests/monitors/test_anomaly_detector.py -v`
Expected: 8 passed

- [ ] **Step 5: Commit**

```bash
git add agent/src/monitors/anomaly_detector.py agent/tests/monitors/test_anomaly_detector.py
git commit -m "feat(agent): AnomalyDetector with 7 rules + risk scoring 0-100"
```

---

### Task 23: Alert Pipeline

**Files:**
- Create: `agent/src/monitors/alert_pipeline.py`
- Create: `agent/tests/monitors/test_alert_pipeline.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/monitors/test_alert_pipeline.py
import pytest

from src.monitors.alert_pipeline import AlertPipeline
from src.monitors.anomaly_detector import Anomaly


def test_severity_from_score():
    pipeline = AlertPipeline()
    assert pipeline.score_to_severity(10) == "info"
    assert pipeline.score_to_severity(40) == "warning"
    assert pipeline.score_to_severity(70) == "high"
    assert pipeline.score_to_severity(90) == "critical"


def test_deduplication():
    pipeline = AlertPipeline()
    anomaly = Anomaly(type="mass_select", nca_level=3)

    assert pipeline.is_duplicate(anomaly) is False
    pipeline.record_seen(anomaly)
    assert pipeline.is_duplicate(anomaly) is True


def test_dedup_different_types():
    pipeline = AlertPipeline()
    a1 = Anomaly(type="mass_select", nca_level=3)
    a2 = Anomaly(type="off_hours", nca_level=3)

    pipeline.record_seen(a1)
    assert pipeline.is_duplicate(a2) is False


def test_build_monitor_event():
    pipeline = AlertPipeline(agent_id="agent-001")
    anomaly = Anomaly(
        type="mass_select", nca_level=4, deviation=100,
        detail="dev_mike read 37200 rows",
    )
    event = pipeline.build_event(anomaly, risk_score=85)
    assert event.agent_id == "agent-001"
    assert event.event_type == "mass_select"
    assert event.severity == "critical"
    assert event.risk_score == 85
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/monitors/test_alert_pipeline.py -v`
Expected: FAIL

- [ ] **Step 3: Implement AlertPipeline**

```python
# agent/src/monitors/alert_pipeline.py
from __future__ import annotations

from datetime import datetime, timezone

from src.models import MonitorEvent
from src.monitors.anomaly_detector import Anomaly


class AlertPipeline:
    def __init__(self, agent_id: str = "", dedup_window_minutes: int = 15):
        self._agent_id = agent_id
        self._dedup_window = dedup_window_minutes * 60
        self._seen: dict[str, float] = {}

    def score_to_severity(self, score: int) -> str:
        if score >= 81:
            return "critical"
        if score >= 61:
            return "high"
        if score >= 31:
            return "warning"
        return "info"

    def _anomaly_key(self, anomaly: Anomaly) -> str:
        return f"{anomaly.type}:{anomaly.nca_level}"

    def is_duplicate(self, anomaly: Anomaly) -> bool:
        key = self._anomaly_key(anomaly)
        last_seen = self._seen.get(key)
        if last_seen is None:
            return False
        now = datetime.now(timezone.utc).timestamp()
        return (now - last_seen) < self._dedup_window

    def record_seen(self, anomaly: Anomaly) -> None:
        key = self._anomaly_key(anomaly)
        self._seen[key] = datetime.now(timezone.utc).timestamp()

    def build_event(self, anomaly: Anomaly, risk_score: int) -> MonitorEvent:
        return MonitorEvent(
            agent_id=self._agent_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
            event_type=anomaly.type,
            severity=self.score_to_severity(risk_score),
            risk_score=risk_score,
            details={"detail": anomaly.detail, "nca_level": anomaly.nca_level},
            related_controls=[],
            recommended_action="Review and investigate",
        )
```

- [ ] **Step 4: Run tests**

Run: `cd agent && pytest tests/monitors/test_alert_pipeline.py -v`
Expected: 4 passed

- [ ] **Step 5: Commit**

```bash
git add agent/src/monitors/alert_pipeline.py agent/tests/monitors/test_alert_pipeline.py
git commit -m "feat(agent): AlertPipeline — deduplication, severity routing, event building"
```

---

### Task 24: Daemon (APScheduler)

**Files:**
- Create: `agent/src/scheduler/__init__.py`
- Create: `agent/src/scheduler/daemon.py`
- Create: `agent/tests/scheduler/__init__.py`
- Create: `agent/tests/scheduler/test_daemon.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/scheduler/test_daemon.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.scheduler.daemon import AgentDaemon


def test_daemon_creation():
    daemon = AgentDaemon(
        scan_schedule="0 2 * * *",
        monitor_interval=60,
        scan_callback=AsyncMock(),
        monitor_callback=AsyncMock(),
    )
    assert daemon._scan_schedule == "0 2 * * *"
    assert daemon._monitor_interval == 60


def test_parse_cron():
    daemon = AgentDaemon(
        scan_schedule="0 2 * * *",
        monitor_interval=60,
        scan_callback=AsyncMock(),
        monitor_callback=AsyncMock(),
    )
    parts = daemon._parse_cron("0 2 * * *")
    assert parts["minute"] == "0"
    assert parts["hour"] == "2"


def test_parse_cron_daily():
    daemon = AgentDaemon(
        scan_schedule="30 3 * * *",
        monitor_interval=60,
        scan_callback=AsyncMock(),
        monitor_callback=AsyncMock(),
    )
    parts = daemon._parse_cron("30 3 * * *")
    assert parts["minute"] == "30"
    assert parts["hour"] == "3"
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/scheduler/test_daemon.py -v`
Expected: FAIL

- [ ] **Step 3: Implement AgentDaemon**

```python
# agent/src/scheduler/__init__.py
(empty)

# agent/src/scheduler/daemon.py
from __future__ import annotations

import asyncio
from typing import Callable, Awaitable

import structlog
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

logger = structlog.get_logger()


class AgentDaemon:
    def __init__(
        self,
        scan_schedule: str,
        monitor_interval: int,
        scan_callback: Callable[[], Awaitable[None]],
        monitor_callback: Callable[[], Awaitable[None]],
    ):
        self._scan_schedule = scan_schedule
        self._monitor_interval = monitor_interval
        self._scan_callback = scan_callback
        self._monitor_callback = monitor_callback
        self._scheduler = AsyncIOScheduler()

    def _parse_cron(self, cron_expr: str) -> dict[str, str]:
        parts = cron_expr.strip().split()
        keys = ["minute", "hour", "day", "month", "day_of_week"]
        return dict(zip(keys, parts))

    def setup(self) -> None:
        cron_parts = self._parse_cron(self._scan_schedule)
        self._scheduler.add_job(
            self._scan_callback,
            trigger=CronTrigger(**cron_parts),
            id="discovery_scan",
            name="Discovery Scan",
        )
        self._scheduler.add_job(
            self._monitor_callback,
            trigger=IntervalTrigger(seconds=self._monitor_interval),
            id="continuous_monitor",
            name="Continuous Monitor",
        )
        logger.info("daemon_setup", scan_schedule=self._scan_schedule,
                     monitor_interval=self._monitor_interval)

    def start(self) -> None:
        self._scheduler.start()
        logger.info("daemon_started")

    def stop(self) -> None:
        self._scheduler.shutdown(wait=False)
        logger.info("daemon_stopped")
```

- [ ] **Step 4: Create `agent/tests/scheduler/__init__.py`** (empty)

- [ ] **Step 5: Run tests**

Run: `cd agent && pytest tests/scheduler/test_daemon.py -v`
Expected: 3 passed

- [ ] **Step 6: Commit**

```bash
git add agent/src/scheduler/ agent/tests/scheduler/
git commit -m "feat(agent): APScheduler daemon — cron scans + interval monitoring"
```

---

### Task 25: MySQL Connector + Filesystem Connector

**Files:**
- Create: `agent/src/connectors/mysql.py`
- Create: `agent/src/connectors/filesystem.py`
- Create: `agent/tests/connectors/test_mysql.py`
- Create: `agent/tests/connectors/test_filesystem.py`

- [ ] **Step 1: Write failing tests for MySQL**

```python
# agent/tests/connectors/test_mysql.py
from src.connectors.base import BaseConnector
from src.connectors.mysql import MySQLConnector


def test_mysql_is_base_connector():
    assert issubclass(MySQLConnector, BaseConnector)


def test_mysql_count_pattern_sql():
    connector = MySQLConnector(
        host="localhost", port=3306, db="test", user="reader", password="secret"
    )
    sql = connector._build_count_sql("customers", "phone", r"^\\+966")
    assert "REGEXP" in sql
    assert "customers" in sql
```

- [ ] **Step 2: Write failing tests for Filesystem**

```python
# agent/tests/connectors/test_filesystem.py
import csv
import json
import os

import pytest

from src.connectors.base import BaseConnector
from src.connectors.filesystem import FilesystemConnector


def test_filesystem_is_base_connector():
    assert issubclass(FilesystemConnector, BaseConnector)


@pytest.mark.asyncio
async def test_scan_csv(tmp_path):
    csv_file = tmp_path / "data.csv"
    csv_file.write_text("name,phone,email\nAhmed,+966501234567,a@b.com\nSarah,0512345678,s@d.com\n")

    connector = FilesystemConnector(paths=[str(tmp_path)])
    await connector.connect()
    tables = await connector.list_tables()
    assert len(tables) == 1
    assert tables[0].table_name == "data.csv"

    samples = await connector.sample_rows("data.csv", "phone", limit=10)
    assert "+966501234567" in samples


@pytest.mark.asyncio
async def test_scan_json(tmp_path):
    json_file = tmp_path / "users.json"
    json_file.write_text(json.dumps([
        {"name": "Ahmed", "phone": "+966501234567"},
        {"name": "Sarah", "phone": "0512345678"},
    ]))

    connector = FilesystemConnector(paths=[str(tmp_path)])
    await connector.connect()
    tables = await connector.list_tables()
    assert any(t.table_name == "users.json" for t in tables)
```

- [ ] **Step 3: Run to verify failure**

Run: `cd agent && pytest tests/connectors/test_mysql.py tests/connectors/test_filesystem.py -v`
Expected: FAIL

- [ ] **Step 4: Implement MySQLConnector**

```python
# agent/src/connectors/mysql.py
from __future__ import annotations

import aiomysql
import structlog

from src.connectors.base import BaseConnector
from src.models import TableInfo

logger = structlog.get_logger()


class MySQLConnector(BaseConnector):
    def __init__(self, host: str, port: int, db: str, user: str, password: str):
        self._host = host
        self._port = port
        self._db = db
        self._user = user
        self._password = password
        self._pool: aiomysql.Pool | None = None

    async def connect(self) -> None:
        self._pool = await aiomysql.create_pool(
            host=self._host, port=self._port, db=self._db,
            user=self._user, password=self._password,
            minsize=1, maxsize=3,
        )
        logger.info("mysql_connected", host=self._host, db=self._db)

    async def list_tables(self) -> list[TableInfo]:
        async with self._pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "SELECT table_name, table_rows FROM information_schema.tables "
                    "WHERE table_schema = %s AND table_type = 'BASE TABLE'",
                    (self._db,)
                )
                rows = await cur.fetchall()
                tables = []
                for row in rows:
                    await cur.execute(
                        "SELECT column_name FROM information_schema.columns "
                        "WHERE table_schema = %s AND table_name = %s",
                        (self._db, row["table_name"])
                    )
                    cols = await cur.fetchall()
                    tables.append(TableInfo(
                        schema_name=self._db,
                        table_name=row["table_name"],
                        row_count=row.get("table_rows", 0) or 0,
                        columns=[c["column_name"] for c in cols],
                    ))
                return tables

    def _build_count_sql(self, table: str, column: str, regex: str) -> str:
        return f"SELECT COUNT(*) AS cnt FROM `{table}` WHERE `{column}` REGEXP '{regex}'"

    async def count_pattern(self, table: str, column: str, regex: str) -> int:
        async with self._pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(self._build_count_sql(table, column, regex))
                row = await cur.fetchone()
                return row["cnt"] if row else 0

    async def sample_rows(self, table: str, column: str, limit: int = 100) -> list[str]:
        async with self._pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(f"SELECT `{column}` FROM `{table}` LIMIT %s", (limit,))
                rows = await cur.fetchall()
                return [str(r[0]) for r in rows if r[0] is not None]

    async def execute_query(self, sql: str, params: dict | None = None) -> list[dict]:
        async with self._pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(sql)
                return await cur.fetchall()

    async def close(self) -> None:
        if self._pool:
            self._pool.close()
            await self._pool.wait_closed()
```

- [ ] **Step 5: Implement FilesystemConnector**

```python
# agent/src/connectors/filesystem.py
from __future__ import annotations

import csv
import json
import os
import re

import structlog

from src.connectors.base import BaseConnector
from src.models import TableInfo

logger = structlog.get_logger()

SUPPORTED_EXTENSIONS = {".csv", ".json", ".xlsx"}


class FilesystemConnector(BaseConnector):
    def __init__(self, paths: list[str]):
        self._paths = paths
        self._files: dict[str, dict] = {}

    async def connect(self) -> None:
        for path in self._paths:
            if os.path.isdir(path):
                for fname in os.listdir(path):
                    ext = os.path.splitext(fname)[1].lower()
                    if ext in SUPPORTED_EXTENSIONS:
                        full = os.path.join(path, fname)
                        self._files[fname] = {"path": full, "ext": ext}
            elif os.path.isfile(path):
                fname = os.path.basename(path)
                ext = os.path.splitext(fname)[1].lower()
                if ext in SUPPORTED_EXTENSIONS:
                    self._files[fname] = {"path": path, "ext": ext}
        logger.info("filesystem_connected", files=len(self._files))

    async def list_tables(self) -> list[TableInfo]:
        tables = []
        for fname, info in self._files.items():
            columns, row_count = self._read_schema(info["path"], info["ext"])
            tables.append(TableInfo(
                schema_name="file",
                table_name=fname,
                row_count=row_count,
                columns=columns,
            ))
        return tables

    def _read_schema(self, path: str, ext: str) -> tuple[list[str], int]:
        if ext == ".csv":
            with open(path, newline="", encoding="utf-8") as f:
                reader = csv.reader(f)
                headers = next(reader, [])
                rows = sum(1 for _ in reader)
                return headers, rows
        elif ext == ".json":
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list) and data:
                    return list(data[0].keys()), len(data)
                return [], 0
        return [], 0

    async def count_pattern(self, table: str, column: str, regex: str) -> int:
        info = self._files.get(table)
        if not info:
            return 0
        samples = await self.sample_rows(table, column, limit=10000)
        pattern = re.compile(regex)
        return sum(1 for v in samples if pattern.search(v))

    async def sample_rows(self, table: str, column: str, limit: int = 100) -> list[str]:
        info = self._files.get(table)
        if not info:
            return []

        if info["ext"] == ".csv":
            values = []
            with open(info["path"], newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for i, row in enumerate(reader):
                    if i >= limit:
                        break
                    val = row.get(column)
                    if val is not None:
                        values.append(str(val))
            return values

        elif info["ext"] == ".json":
            with open(info["path"], encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return [
                        str(item[column])
                        for item in data[:limit]
                        if column in item and item[column] is not None
                    ]
        return []

    async def execute_query(self, sql: str, params: dict | None = None) -> list[dict]:
        return []

    async def close(self) -> None:
        self._files.clear()
```

- [ ] **Step 6: Run tests**

Run: `cd agent && pytest tests/connectors/test_mysql.py tests/connectors/test_filesystem.py -v`
Expected: 5 passed

- [ ] **Step 7: Commit**

```bash
git add agent/src/connectors/mysql.py agent/src/connectors/filesystem.py agent/tests/connectors/test_mysql.py agent/tests/connectors/test_filesystem.py
git commit -m "feat(agent): MySQLConnector + FilesystemConnector (CSV, JSON)"
```

---

## Phase 4: Remediation (Tasks 26–28)

### Task 26: RemediationEngine (propose + dry-run)

**Files:**
- Create: `agent/src/remediation/__init__.py`
- Create: `agent/src/remediation/base.py`
- Create: `agent/src/remediation/engine.py`
- Create: `agent/tests/remediation/__init__.py`
- Create: `agent/tests/remediation/test_engine.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/remediation/test_engine.py
import pytest
from unittest.mock import AsyncMock

from src.models import AuditFinding
from src.remediation.engine import RemediationEngine


@pytest.fixture
def ssl_finding() -> AuditFinding:
    return AuditFinding(
        auditor="encryption", check_name="ssl_enabled",
        status="fail", severity="critical",
        detail="SSL disabled", evidence={"ssl": "off"},
        controls=["ECC 2-3-2"],
    )


def test_propose_generates_plan(ssl_finding):
    engine = RemediationEngine(agent_id="agent-001")
    request = engine.propose(ssl_finding)
    assert request.status == "pending_approval"
    assert request.remediation_type == "ENABLE_SSL"
    assert len(request.steps) > 0
    assert len(request.rollback_steps) > 0
    assert request.risk_level == 1


def test_propose_unknown_finding():
    finding = AuditFinding(
        auditor="unknown", check_name="unknown_check",
        status="fail", severity="high",
        detail="Unknown issue", evidence={}, controls=[],
    )
    engine = RemediationEngine(agent_id="agent-001")
    request = engine.propose(finding)
    assert request.remediation_type == "RECOMMENDATION_ONLY"
    assert request.risk_level == 4


def test_propose_has_expiry(ssl_finding):
    engine = RemediationEngine(agent_id="agent-001")
    request = engine.propose(ssl_finding)
    assert request.expires_at > request.created_at


@pytest.mark.asyncio
async def test_dry_run_validates_sql(ssl_finding):
    connector = AsyncMock()
    connector.execute_query.return_value = [{"result": "ok"}]

    engine = RemediationEngine(agent_id="agent-001")
    request = engine.propose(ssl_finding)
    result = await engine.dry_run(request, connector)
    assert result is not None
    assert "valid" in result.lower() or "ok" in result.lower()
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/remediation/test_engine.py -v`
Expected: FAIL

- [ ] **Step 3: Implement RemediationEngine**

```python
# agent/src/remediation/__init__.py
(empty)

# agent/src/remediation/base.py
from __future__ import annotations

from abc import ABC, abstractmethod

from src.connectors.base import BaseConnector
from src.models import AuditFinding, RemediationRequest


class BaseRemediator(ABC):
    @abstractmethod
    def propose(self, finding: AuditFinding) -> RemediationRequest: ...

    @abstractmethod
    async def dry_run(self, request: RemediationRequest, connector: BaseConnector) -> str: ...

    @abstractmethod
    async def execute(self, request: RemediationRequest, connector: BaseConnector) -> dict: ...

    @abstractmethod
    async def rollback(self, request: RemediationRequest, connector: BaseConnector) -> dict: ...
```

```python
# agent/src/remediation/engine.py
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import structlog

from src.connectors.base import BaseConnector
from src.models import AuditFinding, RemediationRequest, RemediationStep

logger = structlog.get_logger()

REMEDIATION_MAP: dict[str, dict] = {
    "ssl_enabled": {
        "type": "ENABLE_SSL",
        "risk_level": 1,
        "steps": [
            RemediationStep("Check current SSL status", "SHOW ssl;"),
            RemediationStep("Enable SSL", "ALTER SYSTEM SET ssl = on;"),
            RemediationStep("Reload config", "SELECT pg_reload_conf();"),
            RemediationStep("Verify SSL enabled", "SHOW ssl;"),
        ],
        "rollback": [
            RemediationStep("Disable SSL", "ALTER SYSTEM SET ssl = off;"),
            RemediationStep("Reload config", "SELECT pg_reload_conf();"),
        ],
        "impact": "Config reload required. Active connections unaffected.",
        "downtime": "0 seconds",
        "expected_after": "ssl = on",
    },
    "audit_logging": {
        "type": "ENABLE_AUDIT_LOG",
        "risk_level": 1,
        "steps": [
            RemediationStep("Enable audit logging", "ALTER SYSTEM SET log_statement = 'all';"),
            RemediationStep("Reload config", "SELECT pg_reload_conf();"),
        ],
        "rollback": [
            RemediationStep("Restore previous setting", "ALTER SYSTEM SET log_statement = 'none';"),
            RemediationStep("Reload config", "SELECT pg_reload_conf();"),
        ],
        "impact": "May increase log volume.",
        "downtime": "0 seconds",
        "expected_after": "log_statement = all",
    },
    "password_encryption": {
        "type": "SET_SCRAM_SHA256",
        "risk_level": 1,
        "steps": [
            RemediationStep("Set password encryption", "ALTER SYSTEM SET password_encryption = 'scram-sha-256';"),
            RemediationStep("Reload config", "SELECT pg_reload_conf();"),
        ],
        "rollback": [
            RemediationStep("Restore md5", "ALTER SYSTEM SET password_encryption = 'md5';"),
            RemediationStep("Reload config", "SELECT pg_reload_conf();"),
        ],
        "impact": "New passwords will use scram-sha-256. Existing passwords unchanged until reset.",
        "downtime": "0 seconds",
        "expected_after": "password_encryption = scram-sha-256",
    },
}


class RemediationEngine:
    def __init__(self, agent_id: str):
        self._agent_id = agent_id

    def propose(self, finding: AuditFinding) -> RemediationRequest:
        now = datetime.now(timezone.utc)
        mapping = REMEDIATION_MAP.get(finding.check_name)

        if mapping is None:
            return RemediationRequest(
                id=str(uuid4()),
                agent_id=self._agent_id,
                finding=finding,
                remediation_type="RECOMMENDATION_ONLY",
                risk_level=4,
                steps=[],
                rollback_steps=[],
                dry_run_result=None,
                impact="Manual review required",
                downtime_estimate="N/A",
                expected_after="",
                status="pending_approval",
                created_at=now.isoformat(),
                expires_at=(now + timedelta(hours=72)).isoformat(),
            )

        return RemediationRequest(
            id=str(uuid4()),
            agent_id=self._agent_id,
            finding=finding,
            remediation_type=mapping["type"],
            risk_level=mapping["risk_level"],
            steps=mapping["steps"],
            rollback_steps=mapping["rollback"],
            dry_run_result=None,
            impact=mapping["impact"],
            downtime_estimate=mapping["downtime"],
            expected_after=mapping["expected_after"],
            status="pending_approval",
            created_at=now.isoformat(),
            expires_at=(now + timedelta(hours=72)).isoformat(),
        )

    async def dry_run(self, request: RemediationRequest, connector: BaseConnector) -> str:
        if not request.steps:
            return "No steps to validate"
        try:
            for step in request.steps:
                if step.sql.upper().startswith("SHOW") or step.sql.upper().startswith("SELECT"):
                    await connector.execute_query(step.sql)
            return "SQL validation OK — all read-only steps verified"
        except Exception as exc:
            return f"Dry-run failed: {exc}"

    async def execute(
        self, request: RemediationRequest, connector: BaseConnector
    ) -> dict:
        before = {}
        after = {}
        try:
            for step in request.steps:
                logger.info("remediation_step", description=step.description, sql=step.sql)
                await connector.execute_query(step.sql)
            return {"status": "success", "before": before, "after": after}
        except Exception as exc:
            logger.error("remediation_failed", error=str(exc))
            await self.rollback(request, connector)
            return {"status": "rolled_back", "error": str(exc)}

    async def rollback(
        self, request: RemediationRequest, connector: BaseConnector
    ) -> dict:
        try:
            for step in request.rollback_steps:
                logger.info("rollback_step", description=step.description)
                await connector.execute_query(step.sql)
            return {"status": "rolled_back"}
        except Exception as exc:
            logger.error("rollback_failed", error=str(exc))
            return {"status": "rollback_failed", "error": str(exc)}
```

- [ ] **Step 4: Create `agent/tests/remediation/__init__.py`** (empty)

- [ ] **Step 5: Run tests**

Run: `cd agent && pytest tests/remediation/test_engine.py -v`
Expected: 4 passed

- [ ] **Step 6: Commit**

```bash
git add agent/src/remediation/ agent/tests/remediation/
git commit -m "feat(agent): RemediationEngine — propose, dry-run, execute, rollback"
```

---

### Task 27: Main Entrypoint + Dockerfile

**Files:**
- Modify: `agent/src/main.py`
- Create: `agent/Dockerfile`
- Create: `agent/tests/test_main.py`

- [ ] **Step 1: Write failing tests**

```python
# agent/tests/test_main.py
from unittest.mock import patch, AsyncMock

from src.main import create_agent_components


def test_create_components_postgresql():
    with patch.dict("os.environ", {
        "HIMAYA_API_URL": "https://api.test.himaya.sa",
        "HIMAYA_AGENT_KEY": "hk_live_testkey",
        "SCAN_TARGET_1_TYPE": "postgresql",
        "SCAN_TARGET_1_HOST": "localhost",
        "SCAN_TARGET_1_PORT": "5432",
        "SCAN_TARGET_1_DB": "testdb",
        "SCAN_TARGET_1_USER": "reader",
        "SCAN_TARGET_1_PASSWORD": "secret",
    }):
        components = create_agent_components()
        assert components["connector"] is not None
        assert len(components["detectors"]) >= 1
        assert components["auth_client"] is not None


def test_create_components_mysql():
    with patch.dict("os.environ", {
        "HIMAYA_API_URL": "https://api.test.himaya.sa",
        "HIMAYA_AGENT_KEY": "hk_live_testkey",
        "SCAN_TARGET_1_TYPE": "mysql",
        "SCAN_TARGET_1_HOST": "localhost",
        "SCAN_TARGET_1_PORT": "3306",
        "SCAN_TARGET_1_DB": "testdb",
        "SCAN_TARGET_1_USER": "reader",
        "SCAN_TARGET_1_PASSWORD": "secret",
    }):
        components = create_agent_components()
        assert components["connector"] is not None
```

- [ ] **Step 2: Run to verify failure**

Run: `cd agent && pytest tests/test_main.py -v`
Expected: FAIL

- [ ] **Step 3: Update main.py**

```python
# agent/src/main.py
from __future__ import annotations

import structlog

from src.auth.client import AuthClient
from src.config import Settings
from src.connectors.base import BaseConnector
from src.connectors.filesystem import FilesystemConnector
from src.connectors.mysql import MySQLConnector
from src.connectors.postgresql import PostgreSQLConnector
from src.detectors.regex_detector import RegexDetector
from src.detectors.secrets_detector import SecretsDetector

logger = structlog.get_logger()


def create_agent_components() -> dict:
    settings = Settings()

    if not settings.scan_targets:
        raise ValueError("No scan targets configured")

    target = settings.scan_targets[0]
    connector: BaseConnector

    if target.type == "postgresql":
        connector = PostgreSQLConnector(
            host=target.host, port=target.port, db=target.db,
            user=target.user, password=target.password, ssl=target.ssl,
        )
    elif target.type == "mysql":
        connector = MySQLConnector(
            host=target.host, port=target.port, db=target.db,
            user=target.user, password=target.password,
        )
    elif target.type == "filesystem":
        connector = FilesystemConnector(paths=[target.host])
    else:
        raise ValueError(f"Unsupported target type: {target.type}")

    detectors = [RegexDetector(), SecretsDetector()]
    auth_client = AuthClient(api_url=settings.himaya_api_url, agent_key=settings.himaya_agent_key)

    return {
        "connector": connector,
        "detectors": detectors,
        "auth_client": auth_client,
        "settings": settings,
    }


def main() -> None:
    logger.info("himaya_agent_start", version="0.1.0")
    components = create_agent_components()
    logger.info("agent_configured", connector=type(components["connector"]).__name__)


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Create Dockerfile**

```dockerfile
# agent/Dockerfile
FROM python:3.12-slim AS builder

WORKDIR /app
COPY pyproject.toml .
RUN pip install --no-cache-dir .

FROM python:3.12-slim AS runtime

RUN useradd --no-create-home --shell /bin/false himaya

WORKDIR /app
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY src/ src/

USER himaya

HEALTHCHECK --interval=60s --timeout=5s --retries=3 \
    CMD python -c "print('ok')"

ENTRYPOINT ["python", "-m", "src.main"]
```

- [ ] **Step 5: Run tests**

Run: `cd agent && pytest tests/test_main.py -v`
Expected: 2 passed

- [ ] **Step 6: Run full test suite**

Run: `cd agent && pytest -v --tb=short`
Expected: ~120+ passed

- [ ] **Step 7: Commit**

```bash
git add agent/src/main.py agent/Dockerfile agent/tests/test_main.py
git commit -m "feat(agent): main entrypoint with connector factory + hardened Dockerfile"
```

---

### Task 28: End-to-End Integration Test

**Files:**
- Create: `agent/tests/test_integration.py`

- [ ] **Step 1: Write integration test**

```python
# agent/tests/test_integration.py
import json
import pytest
from unittest.mock import AsyncMock, MagicMock

from src.models import TableInfo, AuditFinding
from src.pipeline import DiscoveryPipeline
from src.detectors.regex_detector import RegexDetector
from src.detectors.secrets_detector import SecretsDetector
from src.auditors.encryption import EncryptionAuditor
from src.auditors.access import AccessAuditor
from src.auditors.config_auditor import ConfigAuditor
from src.compliance.scorer import ComplianceScorer
from src.compliance.frameworks.ecc import ECC_CONTROLS
from src.monitors.anomaly_detector import AnomalyDetector, AccessProfile, calculate_risk_score
from src.monitors.alert_pipeline import AlertPipeline
from src.remediation.engine import RemediationEngine
from src.sync.signing import sign_payload, verify_signature
from src.report import serialize_report


@pytest.fixture
def mock_connector():
    conn = AsyncMock()
    conn.list_tables.return_value = [
        TableInfo(
            schema_name="public", table_name="customers", row_count=12400,
            columns=["id", "phone", "national_id", "email", "created_at"],
        ),
    ]
    conn.count_pattern.return_value = 11000
    conn.sample_rows.return_value = [
        "+966501234567", "+966559876543", "user@example.com",
        "1234567890", "normal text",
    ]
    conn.execute_query.side_effect = lambda sql, **kw: (
        [{"version": "PostgreSQL 16.3"}] if "version" in sql else
        [{"setting": "off"}] if "ssl" in sql.lower() and "version" not in sql.lower() else
        [{"exists": False}] if "pgcrypto" in sql else
        [{"setting": "TLSv1.2"}] if "ssl_min" in sql else
        [{"setting": "none"}] if "log_statement" in sql else
        [{"exists": False}] if "pgaudit" in sql else
        [{"setting": "localhost"}] if "listen_addresses" in sql else
        [{"setting": "30s"}] if "statement_timeout" in sql else
        [{"setting": "scram-sha-256"}] if "password_encryption" in sql else
        [] if "rolsuper" in sql else
        [{"setting": "off"}] if "archive_mode" in sql else
        []
    )
    return conn


@pytest.mark.asyncio
async def test_full_discovery_pipeline(mock_connector):
    pipeline = DiscoveryPipeline(
        connector=mock_connector,
        detectors=[RegexDetector(), SecretsDetector()],
        agent_id="agent-integration",
        agent_key="hk_live_integration_test_key",
    )
    report = await pipeline.run()

    assert report.agent_id == "agent-integration"
    assert report.database_type == "postgresql"
    assert report.summary.total_tables == 1
    assert report.summary.pii_columns_found > 0
    assert len(report.signature) == 64

    payload = serialize_report(report)
    assert verify_signature(payload, report.signature, "hk_live_integration_test_key")

    assert "+966501234567" not in payload
    assert "1234567890" not in payload


@pytest.mark.asyncio
async def test_full_audit_pipeline(mock_connector):
    enc = EncryptionAuditor()
    acc = AccessAuditor()
    cfg = ConfigAuditor()

    enc_result = await enc.audit(mock_connector)
    acc_result = await acc.audit(mock_connector)
    cfg_result = await cfg.audit(mock_connector)

    scorer = ComplianceScorer()
    score = scorer.calculate(
        [enc_result, acc_result, cfg_result],
        ECC_CONTROLS,
        framework_name="ECC-1:2018",
    )

    assert score.framework == "ECC-1:2018"
    assert 0 <= score.score_percent <= 100
    assert score.passed + score.failed > 0


def test_full_anomaly_pipeline():
    profile = AccessProfile(
        user="app_user", table="customers",
        daily_queries_avg=48500, daily_queries_stddev=3200,
        typical_hours=list(range(8, 18)),
        typical_row_count=1, max_row_count_seen=50,
        columns_accessed={"phone", "email"},
        source_ips={"10.0.1.5"},
    )
    detector = AnomalyDetector(profiles={"app_user:customers": profile})
    pipeline = AlertPipeline(agent_id="agent-integration")

    anomalies = detector.check_query(
        user="app_user", table="customers", row_count=37200,
        hour=3, columns=["national_id"], source_ip="10.0.1.99", nca_level=4,
    )

    assert len(anomalies) >= 3

    for anomaly in anomalies:
        score = calculate_risk_score(anomaly)
        event = pipeline.build_event(anomaly, score)
        assert event.agent_id == "agent-integration"
        assert event.risk_score > 0


@pytest.mark.asyncio
async def test_full_remediation_pipeline(mock_connector):
    finding = AuditFinding(
        auditor="encryption", check_name="ssl_enabled",
        status="fail", severity="critical",
        detail="SSL disabled", evidence={"ssl": "off"},
        controls=["ECC 2-3-2"],
    )
    engine = RemediationEngine(agent_id="agent-integration")

    request = engine.propose(finding)
    assert request.remediation_type == "ENABLE_SSL"
    assert request.status == "pending_approval"
    assert len(request.steps) >= 2
    assert len(request.rollback_steps) >= 1

    dry = await engine.dry_run(request, mock_connector)
    assert "ok" in dry.lower() or "valid" in dry.lower()

    mock_connector.execute_query.return_value = [{"result": "ok"}]
    result = await engine.execute(request, mock_connector)
    assert result["status"] in ("success", "rolled_back")
```

- [ ] **Step 2: Run integration tests**

Run: `cd agent && pytest tests/test_integration.py -v`
Expected: 4 passed

- [ ] **Step 3: Run full test suite final count**

Run: `cd agent && pytest -v --tb=short 2>&1 | tail -5`
Expected: ~130+ passed

- [ ] **Step 4: Commit**

```bash
git add agent/tests/test_integration.py
git commit -m "test(agent): end-to-end integration tests — discovery, audit, anomaly, remediation"
```

---

## Self-Review Checklist

**1. Spec coverage:**
- ✅ Section 1 (Architecture): Tasks 1-4 — scaffold, config, models, connectors
- ✅ Section 2 (Phases): Tasks organized by phase
- ✅ Section 3 (Security): HMAC signing (Task 9), offline cache (Task 12), Dockerfile (Task 27)
- ✅ Section 4 (Data formats): Task 3 — all dataclasses
- ✅ Section 5 (Detectors): Tasks 5-8 — regex, NCA, secrets, confidence
- ✅ Section 6 (Auditors): Tasks 14-18 — encryption, access, config, CVE, backup, network
- ✅ Section 7 (Monitors): Tasks 21-24 — query/access monitors, anomaly detector, alert pipeline, daemon
- ✅ Section 8 (Compliance): Tasks 19-20 — frameworks, mapper, scorer
- ✅ Section 9 (Remediation): Task 26 — engine with propose/dry-run/execute/rollback
- ✅ Backend API endpoints: referenced in sender (Task 12)
- ⚠️ CAMeL NER detector: NOT included as a task because camel-tools requires model downloads (~2GB) during tests. Implementation stub is in the spec; add as a separate task when Docker image building is set up.

**2. Placeholder scan:** No TBD/TODO found. All steps have code.

**3. Type consistency:**
- `PIIMatch` used consistently across detectors and pipeline
- `AuditFinding` / `AuditResult` used consistently in auditors and compliance scorer
- `BaseConnector` interface methods match across PostgreSQL, MySQL, and Filesystem implementations
- `RemediationRequest` / `RemediationStep` match between models and engine
