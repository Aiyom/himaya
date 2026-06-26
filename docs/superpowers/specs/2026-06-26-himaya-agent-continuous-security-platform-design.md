# Himaya Agent — Continuous Security Platform Design

**Дата:** 2026-06-26
**Статус:** Draft
**Контекст:** Полный дизайн on-premise агента: от PII-детекции до автоматического исправления. Заменяет секцию 4 ("Agent") из `2026-06-22-himaya-security-first-architecture-design.md`.

---

## Принятые решения

| Решение | Выбор | Обоснование |
|---|---|---|
| Архитектура | Plugin-based (ABC для каждого компонента) | Расширяемость: новый коннектор/детектор = новый класс, 0 изменений в ядре |
| Коннекторы MVP | PostgreSQL + MySQL + файлы (CSV, Excel, JSON) | 90%+ рынка Saudi; файлы — для legacy-клиентов |
| Режим работы | Daemon (APScheduler) | Cron-сканы + непрерывный мониторинг одновременно |
| Arabic NER | CAMeL Tools, сразу в Фазе 1 | Вбэйкан в Docker image, работает offline, критичен для арабских имён/адресов |
| Подсчёт PII | SQL-first (COUNT WHERE regex) | Не тянем данные в агент — считаем в БД клиента |
| Подпись отчётов | HMAC-SHA256 | Защита от подмены отчёта на пути agent → cloud |
| Offline mode | Encrypted SQLite cache | Агент работает даже без связи с cloud |
| Remediation | Только с подтверждением DPO | Агент никогда не меняет ничего автоматически |
| Scope | 4 фазы, 13 недель, ~160 тестов | Discovery → Compliance → Monitoring → Remediation |

---

## 1. Архитектура

### Структура проекта

```
agent/
├── src/
│   ├── main.py                  # Entrypoint: init → daemon loop
│   ├── config.py                # Pydantic Settings из env
│   ├── pipeline.py              # Orchestrator: connect → detect → audit → score → report → sync
│   │
│   ├── connectors/              # Подключение к источникам данных
│   │   ├── base.py              # BaseConnector ABC
│   │   ├── postgresql.py
│   │   ├── mysql.py
│   │   └── filesystem.py        # CSV, Excel, JSON
│   │
│   ├── detectors/               # Обнаружение PII / secrets
│   │   ├── base.py              # BaseDetector ABC
│   │   ├── regex_detector.py    # Saudi patterns: ID, Iqama, phone, IBAN
│   │   ├── ner_detector.py      # CAMeL Tools: арабские имена, адреса, мед. данные
│   │   ├── secrets_detector.py  # API keys, passwords, tokens в коде/конфигах
│   │   └── classifier.py        # NCA уровень 1-4
│   │
│   ├── auditors/                # Проверка безопасности инфраструктуры
│   │   ├── base.py              # BaseAuditor ABC
│   │   ├── encryption.py        # TDE, pgcrypto, SSL
│   │   ├── access.py            # Роли, привилегии, default accounts
│   │   ├── config.py            # Параметры PostgreSQL/MySQL
│   │   ├── cve.py               # Версия → CVE database
│   │   ├── backup.py            # Наличие, свежесть, шифрование backup
│   │   └── network.py           # SSL, listen_addresses, pg_hba.conf
│   │
│   ├── monitors/                # Непрерывное наблюдение (daemon)
│   │   ├── base.py              # BaseMonitor ABC
│   │   ├── query_monitor.py     # pg_stat_statements анализ
│   │   ├── access_monitor.py    # pg_stat_activity, новые подключения
│   │   └── anomaly_detector.py  # UEBA: baseline + отклонения
│   │
│   ├── compliance/              # Маппинг на фреймворки
│   │   ├── frameworks/
│   │   │   ├── ecc.py           # NCA ECC-1:2018 (108 контролей)
│   │   │   ├── pdpl.py          # PDPL (43 статьи)
│   │   │   └── ncnicc.py        # NCNICC-1:2025 (65 контролей)
│   │   ├── mapper.py            # finding → control mapping
│   │   ├── scorer.py            # Compliance % по фреймворку
│   │   └── report.py            # ComplianceReport generation
│   │
│   ├── remediation/             # Автоматическое исправление
│   │   ├── base.py              # BaseRemediator ABC
│   │   ├── engine.py            # propose → dry-run → wait approval → execute → verify
│   │   ├── config_fix.py        # SSL, audit log, password policy
│   │   ├── access_fix.py        # REVOKE, RLS, remove defaults
│   │   └── rollback.py          # Откат при ошибке
│   │
│   ├── auth/
│   │   └── client.py            # API key → JWT обмен, авто-refresh
│   │
│   ├── sync/
│   │   ├── sender.py            # HTTPS отправка в cloud, retry, queue
│   │   ├── signing.py           # HMAC-SHA256 подпись
│   │   └── offline_cache.py     # Encrypted SQLite при отсутствии связи
│   │
│   └── scheduler/
│       └── daemon.py            # APScheduler: cron-задачи + interval-мониторинг
│
├── tests/                       # ~160 тестов по 4 фазам
├── Dockerfile                   # python-slim + CAMeL models baked in
└── pyproject.toml
```

### Plugin ABCs

```python
class BaseConnector(ABC):
    @abstractmethod
    async def connect(self) -> None: ...
    @abstractmethod
    async def list_tables(self) -> list[TableInfo]: ...
    @abstractmethod
    async def count_pattern(self, table, column, regex) -> int: ...
    @abstractmethod
    async def sample_rows(self, table, column, limit=100) -> list[str]: ...
    @abstractmethod
    async def execute_query(self, sql: str) -> list[dict]: ...
    @abstractmethod
    async def close(self) -> None: ...

class BaseDetector(ABC):
    @abstractmethod
    def detect(self, values: list[str]) -> list[PIIMatch]: ...
    @abstractmethod
    def supported_types(self) -> list[str]: ...

class BaseAuditor(ABC):
    @abstractmethod
    async def audit(self, connector: BaseConnector) -> AuditResult: ...
    @abstractmethod
    def controls_covered(self) -> list[str]: ...

class BaseMonitor(ABC):
    @abstractmethod
    async def collect(self, connector: BaseConnector) -> list[MonitorEvent]: ...
    @abstractmethod
    async def analyze(self, events: list[MonitorEvent]) -> list[Anomaly]: ...

class BaseRemediator(ABC):
    @abstractmethod
    async def propose(self, finding: AuditFinding) -> RemediationPlan: ...
    @abstractmethod
    async def dry_run(self, plan: RemediationPlan) -> DryRunResult: ...
    @abstractmethod
    async def execute(self, plan: RemediationPlan) -> RemediationResult: ...
    @abstractmethod
    async def rollback(self, plan: RemediationPlan) -> RollbackResult: ...
```

### Pipeline — основной цикл

```
Connector.connect()
    → Connector.list_tables()
    → Connector.count_pattern(regex)      # SQL-first подсчёт в БД клиента
    → Connector.sample_rows(limit=100)    # только для confidence scoring
    → Detector.detect(samples)            # regex + CAMeL NER
    → Classifier.classify(matches)        # NCA уровень 1-4
    → Auditor.audit(connector)            # проверка безопасности
    → ComplianceMapper.map(findings)      # ECC/PDPL/NCNICC mapping
    → ComplianceScorer.calculate()        # compliance %
    → Report.build()                      # метаданные, 0 реальных данных
    → Signing.sign(report)                # HMAC-SHA256
    → Sender.send(signed_report)          # → Himaya cloud
    → OfflineCache.store() [if offline]   # encrypted SQLite fallback
```

---

## 2. Фазы реализации

### Фаза 1: Discovery (4 недели)

**Цель:** Найти все персональные данные, классифицировать по NCA, показать на dashboard.

| Неделя | Задачи | Тесты |
|--------|--------|-------|
| 1 | BaseConnector ABC, PostgreSQLConnector, config.py | 15 |
| 2 | RegexDetector (Saudi ID, Iqama, phone, IBAN, email), NCAClassifier | 20 |
| 3 | CAMeL NER detector, SecretsDetector, confidence scoring | 15 |
| 4 | Pipeline orchestrator, ScanReport, HMAC signing, sender, offline cache | 15 |

**Результат:** `POST /agent-api/v1/reports/scan` — метаданные PII на dashboard.

**Тесты:** ~65

### Фаза 2: Compliance (3 недели)

**Цель:** Проверить безопасность инфраструктуры, маппинг на NCA/PDPL, compliance score.

| Неделя | Задачи | Тесты |
|--------|--------|-------|
| 5 | EncryptionAuditor, AccessAuditor, ConfigAuditor | 15 |
| 6 | CVEAuditor, BackupAuditor, NetworkAuditor | 12 |
| 7 | ECC/PDPL/NCNICC frameworks, ComplianceMapper, ComplianceScorer, ComplianceReport | 13 |

**Результат:** `POST /agent-api/v1/reports/compliance` — compliance % по фреймворкам.

**Тесты:** ~40

### Фаза 3: Monitoring (3 недели)

**Цель:** Непрерывный мониторинг, UEBA, anomaly detection, alerting.

| Неделя | Задачи | Тесты |
|--------|--------|-------|
| 8 | QueryMonitor (pg_stat_statements), AccessMonitor (pg_stat_activity), daemon setup | 12 |
| 9 | AccessProfile baseline (7-дневное обучение), AnomalyDetector (7 правил), risk scoring | 12 |
| 10 | Alert pipeline (deduplicate → score → route), syslog integration, MySQLConnector, FilesystemConnector | 8 |

**Результат:** `POST /agent-api/v1/events` — real-time аномалии на dashboard.

**Тесты:** ~32

### Фаза 4: Remediation (3 недели)

**Цель:** Автоматическое исправление с подтверждением DPO, dry-run, rollback.

| Неделя | Задачи | Тесты |
|--------|--------|-------|
| 11 | RemediationEngine (propose, dry_run), ConfigFix (SSL, audit log) | 8 |
| 12 | AccessFix (REVOKE, RLS), rollback mechanism | 8 |
| 13 | Dashboard integration (approval flow), end-to-end pipeline, итоговые тесты | 7 |

**Результат:** `POST /agent-api/v1/remediation/propose`, `GET .../pending`, `POST .../approve`.

**Тесты:** ~23

**Итого: 13 недель, ~160 тестов.**

---

## 3. Безопасность агента

### Docker hardening

```dockerfile
FROM python:3.12-slim AS runtime
RUN useradd --no-create-home --shell /bin/false himaya
USER himaya
# Read-only filesystem, no capabilities
# HEALTHCHECK для мониторинга
```

```yaml
# docker-compose фрагмент
security_opt: ["no-new-privileges:true"]
read_only: true
cap_drop: ["ALL"]
tmpfs: ["/tmp:noexec,nosuid,size=100m"]
networks: ["client_internal"]  # только внутренняя сеть клиента
```

### Аутентификация

- Agent key (256-bit) хранится в env variable, показывается один раз при регистрации
- `POST /agent-api/v1/token` — обмен API key → JWT (15 мин)
- Все запросы — через JWT
- API key можно отозвать/ротировать из dashboard
- Agent привязан к tenant_id

### Offline mode

```python
class OfflineCache:
    # Encrypted SQLite (AES-256-GCM)
    # Ключ шифрования из agent key (HKDF derivation)
    
    async def store_report(self, report: ScanReport):
        encrypted = self.encrypt(report.json())
        self.db.execute("INSERT INTO cache (type, payload, ts) VALUES (?, ?, ?)",
                        ("scan_report", encrypted, now()))
    
    async def flush_when_online(self, sender: Sender):
        rows = self.db.execute("SELECT * FROM cache ORDER BY ts")
        for row in rows:
            decrypted = self.decrypt(row.payload)
            await sender.send(decrypted)
            self.db.execute("DELETE FROM cache WHERE id = ?", (row.id,))
```

### Remediation safety

1. Отдельные DB credentials для remediation (не те что для чтения)
2. Каждое действие логируется ДО и ПОСЛЕ
3. Rollback план генерируется ПЕРЕД выполнением
4. Таймаут: если DPO не подтвердил за 72 часа — reminder
5. Критические действия требуют MFA подтверждение DPO
6. Максимум 1 remediation за раз — не батчить

### Принцип "данные не покидают клиента"

| Компонент | Где работает | Что видит |
|---|---|---|
| CAMeL NER + regex + аудиторы | В агенте у клиента | Реальные данные → выдаёт только метаданные |
| Мониторы | В агенте у клиента | pg_stat_* → выдаёт только аномалии |
| Dashboard | Himaya cloud в KSA | Только метаданные и аномалии |
| Jais LLM | Himaya GPU сервер в KSA | Только ответы wizard'а, 0 клиентских данных |

---

## 4. Форматы данных

### ScanReport — результат Discovery

```python
@dataclass
class ScanReport:
    agent_id: str
    timestamp: str                          # ISO 8601
    database_type: str                      # "postgresql" | "mysql"
    database_version: str

    tables: list[TableScan]
    summary: ScanSummary
    signature: str                          # HMAC-SHA256

@dataclass
class TableScan:
    schema_name: str
    table_name: str
    row_count: int
    columns: list[ColumnScan]

@dataclass
class ColumnScan:
    column_name: str
    data_type: str                          # varchar, text, integer...
    pii_types: list[PIIDetection]

@dataclass
class PIIDetection:
    pii_type: str                           # "saudi_national_id", "phone_sa", "arabic_name"...
    detector: str                           # "regex" | "ner" | "secrets"
    confidence: float                       # 0.0 - 1.0
    match_count: int                        # COUNT из SQL, не из sample
    sample_match_rate: float                # % совпадений в sample (100 строк)
    nca_level: int                          # 1-4
    nca_category: str                       # "بيانات شخصية عامة" и т.д.
    # НИКАКИХ реальных значений — только метрики

@dataclass
class ScanSummary:
    total_tables: int
    total_columns: int
    pii_columns_found: int
    by_nca_level: dict[int, int]            # {4: 2, 3: 5, 2: 8, 1: 12}
    by_pii_type: dict[str, int]             # {"phone_sa": 3, "saudi_national_id": 2}
    high_risk_tables: list[str]             # таблицы с NCA 3-4
```

### MonitorEvent — аномалии

```python
@dataclass
class MonitorEvent:
    agent_id: str
    timestamp: str
    event_type: str                         # "mass_select", "off_hours", "new_accessor"...
    severity: str                           # "info" | "warning" | "high" | "critical"
    risk_score: int                         # 0-100

    details: dict                           # специфичные для типа события
    # Пример для mass_select:
    # {
    #     "user": "dev_mike",
    #     "table": "customers",
    #     "rows_accessed": 37200,
    #     "baseline_max": 50,
    #     "deviation_factor": 744,
    #     "nca_level": 3,
    #     "source_ip": "10.0.1.99",
    # }

    related_controls: list[str]             # ["ECC 2-2-3", "PDPL art-14"]
    recommended_action: str                 # "Проверить легитимность запроса"
    signature: str
```

### ComplianceReport

```python
@dataclass
class ComplianceReport:
    agent_id: str
    timestamp: str

    frameworks: list[FrameworkScore]
    control_results: list[ControlResult]
    top_risks: list[Risk]
    recommendations: list[Recommendation]
    delta: ComplianceDelta                  # vs предыдущий скан
    signature: str

@dataclass
class FrameworkScore:
    framework: str                          # "ECC-1:2018", "PDPL", "NCNICC-1:2025"
    total_controls: int
    automatable: int
    manual: int
    passed: int
    failed: int
    score_percent: float

@dataclass
class ControlResult:
    control_id: str                         # "ECC 2-3-1", "PDPL art-14"
    title: str                              # На арабском
    status: str                             # "pass" | "fail" | "manual_review"
    evidence: dict | None                   # что проверили
    remediation_hint: str | None            # как исправить
```

### RemediationRequest / Result

```python
@dataclass
class RemediationRequest:
    id: str                                 # UUID
    agent_id: str
    finding: AuditFinding
    remediation_type: str
    risk_level: int                         # 1-4

    steps: list[RemediationStep]            # SQL который выполнится
    rollback_steps: list[RemediationStep]
    dry_run_result: str | None
    impact: str
    downtime_estimate: str
    expected_after: str

    status: str                             # "pending_approval" | "approved" | "executed" | "rolled_back" | "rejected"
    created_at: str
    expires_at: str                         # +72 часа
    approved_by: str | None
    approved_at: str | None

@dataclass
class RemediationResult:
    request_id: str
    status: str                             # "success" | "failed" | "rolled_back"
    before: dict
    after: dict
    error: str | None
    executed_at: str
    signature: str
```

### Конфигурация агента

```bash
# .env — единственный источник конфигурации
HIMAYA_API_URL=https://api.himaya.sa
HIMAYA_AGENT_KEY=hk_live_...                # 256-bit, показывается один раз

# Targets — что сканировать
SCAN_TARGET_1_TYPE=postgresql
SCAN_TARGET_1_HOST=10.0.1.5
SCAN_TARGET_1_PORT=5432
SCAN_TARGET_1_DB=production
SCAN_TARGET_1_USER=himaya_reader            # read-only credentials
SCAN_TARGET_1_PASSWORD=...
SCAN_TARGET_1_SSL=require

# Remediation — отдельные credentials
REMEDIATION_TARGET_1_USER=himaya_admin
REMEDIATION_TARGET_1_PASSWORD=...

# Расписание
SCAN_SCHEDULE=0 2 * * *                     # daily в 02:00
MONITOR_INTERVAL=60                         # каждые 60 секунд
```

---

## 5. Детекторы

### Regex Detector — Saudi-specific паттерны

```python
SAUDI_PATTERNS = {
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
        "regex": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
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
```

### SQL-first подсчёт

```python
async def count_pattern(self, table: str, column: str, regex: str) -> int:
    """Считаем В БАЗЕ КЛИЕНТА, не тянем данные в агент."""
    # PostgreSQL
    sql = "SELECT COUNT(*) FROM {table} WHERE {column}::text ~ :regex"
    # MySQL
    sql = "SELECT COUNT(*) FROM {table} WHERE {column} REGEXP :regex"
    result = await self.connector.execute_query(sql, {"regex": regex})
    return result[0]["count"]
```

### Contextual Confidence Scoring

```python
def calculate_confidence(
    column_name: str,
    pii_type: str,
    match_count: int,
    total_rows: int,
    sample_match_rate: float,
) -> float:
    score = 0.0

    # 1. Имя колонки совпадает с hint'ом? (+0.4)
    pattern = SAUDI_PATTERNS[pii_type]
    if any(hint in column_name.lower() for hint in pattern["column_hints"]):
        score += 0.4

    # 2. Regex match rate в sample (+0.3 max)
    score += min(sample_match_rate * 0.3, 0.3)

    # 3. Плотность совпадений (match_count / total_rows) (+0.2 max)
    density = match_count / total_rows if total_rows > 0 else 0
    score += min(density * 0.2, 0.2)

    # 4. Тип данных колонки совместим? (+0.1)
    # varchar/text для строк, numeric для ID — базовая проверка
    score += 0.1  # упрощённо

    return min(round(score, 2), 1.0)

# Пороги:
# >= 0.8: high confidence → автоматически маркируем как PII
# 0.5-0.8: medium → маркируем, но с пометкой "требует проверки"
# < 0.5: low → показываем как "возможный PII", не считаем в compliance
```

### CAMeL Tools NER Detector

```python
class CAMeLNERDetector(BaseDetector):
    """Арабские имена, адреса, медицинские термины."""

    def __init__(self):
        from camel_tools.ner import NERecognizer
        self.ner = NERecognizer.pretrained()

    def detect(self, values: list[str]) -> list[PIIMatch]:
        matches = []
        for value in values:
            entities = self.ner.predict(value)
            for entity in entities:
                if entity.label in ("PER", "LOC", "ORG"):
                    matches.append(PIIMatch(
                        pii_type=self._map_label(entity.label),
                        detector="ner",
                        confidence=entity.score,
                    ))
        return matches

    def _map_label(self, label: str) -> str:
        return {
            "PER": "arabic_person_name",
            "LOC": "arabic_address",
            "ORG": "arabic_org_name",
        }[label]

    # NCA mapping:
    # arabic_person_name → NCA 3 (بيانات شخصية حساسة)
    # arabic_address → NCA 2 (بيانات شخصية عامة)
    # arabic_org_name → NCA 1 (بيانات عامة)
```

### Secrets Detector

```python
SECRETS_PATTERNS = {
    "aws_access_key": r"AKIA[0-9A-Z]{16}",
    "aws_secret_key": r"(?i)aws_secret_access_key\s*=\s*[A-Za-z0-9/+=]{40}",
    "generic_api_key": r"(?i)(?:api[_-]?key|apikey)\s*[:=]\s*[A-Za-z0-9_\-]{20,}",
    "jwt_token": r"eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+",
    "private_key": r"-----BEGIN (?:RSA |EC )?PRIVATE KEY-----",
    "password_in_url": r"(?i)://[^:]+:[^@]+@",
    "generic_password": r'(?i)(?:password|passwd|pwd)\s*[:=]\s*["\']?[^\s"\']{8,}',
}
# NCA level: все secrets → NCA 4 (критический)
# Применяется к: файлам (CSV, JSON, config), text-колонкам в БД
```

### NCA Classifier

```python
NCA_LEVELS = {
    4: {
        "name_ar": "بيانات حساسة للغاية",
        "name_en": "Highly Sensitive",
        "types": ["saudi_national_id", "iqama_number", "iban_sa",
                  "credit_card", "passport", "medical_data",
                  "biometric", "criminal_record", "all_secrets"],
        "pdpl_articles": ["art-14", "art-22", "art-24"],
    },
    3: {
        "name_ar": "بيانات شخصية حساسة",
        "name_en": "Sensitive Personal",
        "types": ["phone_sa", "arabic_person_name", "salary",
                  "religious_data", "ethnic_origin"],
        "pdpl_articles": ["art-14", "art-22"],
    },
    2: {
        "name_ar": "بيانات شخصية عامة",
        "name_en": "General Personal",
        "types": ["email", "date_of_birth", "arabic_address",
                  "job_title", "gender"],
        "pdpl_articles": ["art-10", "art-14"],
    },
    1: {
        "name_ar": "بيانات عامة",
        "name_en": "General",
        "types": ["arabic_org_name", "company_name",
                  "public_address"],
        "pdpl_articles": [],
    },
}
```

---

## 6. Аудиторы

### Encryption Auditor

```python
class EncryptionAuditor(BaseAuditor):
    """Проверяет шифрование данных at rest и in transit."""

    CHECKS = {
        "tde_enabled": {
            "postgresql": "SELECT setting FROM pg_file_settings WHERE name = 'ssl'",
            "description": "Data-at-rest encryption (disk-level or tablespace encryption)",
            "note": "PostgreSQL не имеет встроенного TDE — проверяем наличие pgcrypto для column-level или рекомендуем disk encryption",
        },
        "pgcrypto_available": {
            "postgresql": "SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'pgcrypto')",
            "description": "pgcrypto extension для column-level encryption",
        },
        "ssl_enabled": {
            "postgresql": "SHOW ssl",
            "mysql": "SHOW VARIABLES LIKE 'have_ssl'",
            "pass_if": "on",
        },
        "ssl_version": {
            "postgresql": "SHOW ssl_min_protocol_version",
            "pass_if": ">= TLSv1.2",
        },
        "sensitive_columns_encrypted": {
            "check": "Для каждой колонки с NCA 3-4: проверить тип данных bytea (encrypted) vs text (plaintext)",
            "severity": "critical если NCA 4 колонки хранятся в plaintext",
        },
    }

    def controls_covered(self):
        return ["ECC 2-3-1", "ECC 2-3-2", "PDPL art-14", "NCNICC 3-1-1"]
```

### Access Auditor

```python
class AccessAuditor(BaseAuditor):
    """Проверяет роли, привилегии, принцип least privilege."""

    CHECKS = {
        "superuser_accounts": {
            "postgresql": """
                SELECT rolname FROM pg_roles
                WHERE rolsuper = true AND rolname != 'postgres'
            """,
            "pass_if": "empty (только postgres — superuser)",
            "severity": "high",
        },
        "default_passwords": {
            "check": "Попытка подключения с postgres/postgres, admin/admin",
            "severity": "critical",
        },
        "excessive_grants": {
            "postgresql": """
                SELECT grantee, table_schema, table_name, privilege_type
                FROM information_schema.table_privileges
                WHERE table_name IN (:pii_tables)
                  AND privilege_type IN ('INSERT', 'UPDATE', 'DELETE')
            """,
            "pass_if": "Минимальные привилегии на таблицы с PII",
        },
        "row_level_security": {
            "postgresql": """
                SELECT tablename, rowsecurity
                FROM pg_tables
                WHERE tablename IN (:pii_tables)
            """,
            "pass_if": "RLS включен на таблицах с NCA 3-4",
        },
        "shared_accounts": {
            "check": "Accounts used from multiple IPs simultaneously",
            "severity": "high",
        },
    }

    def controls_covered(self):
        return ["ECC 2-2-1", "ECC 2-2-3", "PDPL art-14", "NCNICC 2-2-1"]
```

### Config Auditor

```python
class ConfigAuditor(BaseAuditor):
    """Проверяет конфигурацию PostgreSQL/MySQL."""

    CHECKS = {
        "audit_logging": {
            "postgresql": "SHOW log_statement",
            "pass_if": "in ('all', 'mod', 'ddl')",
            "severity": "high если 'none'",
        },
        "pg_audit_extension": {
            "postgresql": "SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'pgaudit')",
            "pass_if": "true",
        },
        "connection_limit": {
            "postgresql": "SHOW max_connections",
            "check": "Разумный лимит, не 1000+",
        },
        "password_encryption": {
            "postgresql": "SHOW password_encryption",
            "pass_if": "scram-sha-256 (не md5)",
            "severity": "high если md5",
        },
        "listen_addresses": {
            "postgresql": "SHOW listen_addresses",
            "pass_if": "не '*' (не слушает весь мир)",
            "severity": "critical если '*' без firewall",
        },
        "statement_timeout": {
            "postgresql": "SHOW statement_timeout",
            "check": "Есть таймаут (защита от DoS)",
        },
    }

    def controls_covered(self):
        return ["ECC 2-6-1", "ECC 2-1-3"]
```

### CVE Auditor

```python
class CVEAuditor(BaseAuditor):
    """Проверяет версию СУБД на известные уязвимости."""

    async def audit(self, connector):
        version = await connector.execute_query("SELECT version()")
        parsed = self.parse_version(version)

        cves = self.cve_database.lookup(
            product=parsed.product,
            version=parsed.version,
        )

        return AuditResult(
            auditor="cve",
            findings=[
                Finding(
                    cve_id=cve.id,
                    severity=cve.cvss_severity,
                    cvss_score=cve.cvss_score,
                    description=cve.description,
                    fix="Обновить до версии " + cve.fixed_in,
                )
                for cve in cves
            ],
            version_info=parsed,
            eol_status=self.check_eol(parsed),
        )

    # CVE database: обновляется при каждом docker build
    # Источник: NVD (National Vulnerability Database)
    # Хранится: JSON файл внутри Docker image

    def controls_covered(self):
        return ["ECC 2-4-1", "NCNICC 4-1-1"]
```

### Backup Auditor

```python
class BackupAuditor(BaseAuditor):
    """Проверяет наличие и свежесть резервных копий."""

    CHECKS = {
        "pg_basebackup": {
            "postgresql": """
                SELECT pg_last_xact_replay_timestamp(),
                       pg_is_in_recovery(),
                       pg_last_wal_receive_lsn()
            """,
        },
        "latest_backup": {
            "check": "Ищем файлы backup'ов по стандартным путям или pg_stat_archiver",
        },
        "backup_age": {
            "pass_if": "< 24 часов",
            "severity": "high если > 24h, critical если > 72h или нет backup",
        },
        "backup_encrypted": {
            "check": "Файл backup зашифрован (GPG/AES)",
            "severity": "high если NCA 3-4 данные в незашифрованном backup",
        },
    }

    def controls_covered(self):
        return ["ECC 2-8-1", "NCNICC 5-1-1"]
```

### Network Auditor

```python
class NetworkAuditor(BaseAuditor):
    """Проверяет сетевую конфигурацию доступа к СУБД."""

    CHECKS = {
        "ssl_connections": {
            "postgresql": """
                SELECT datname, usename, ssl, client_addr
                FROM pg_stat_ssl JOIN pg_stat_activity USING (pid)
            """,
            "pass_if": "Все подключения через SSL",
            "severity": "critical если есть non-SSL к таблицам с PII",
        },
        "pg_hba_rules": {
            "postgresql": """
                SELECT type, database, user_name, address, auth_method
                FROM pg_hba_file_rules
            """,
            "pass_if": "Нет trust/password (только scram-sha-256), нет 0.0.0.0/0",
            "severity": "critical если trust на любом правиле",
        },
        "external_exposure": {
            "check": "listen_addresses + pg_hba → доступна ли БД из интернета",
            "severity": "critical если да",
        },
    }

    def controls_covered(self):
        return ["ECC 2-3-2", "ECC 2-5-1", "NCNICC 3-2-1"]
```

---

## 7. Мониторы и UEBA

### Query Monitor

Использует `pg_stat_statements` для анализа всех запросов к таблицам с PII.

```python
class QueryMonitor(BaseMonitor):
    INTERVAL = 60  # секунд

    STATEMENTS_QUERY = """
    SELECT userid, dbid, queryid, query, calls, rows,
           total_exec_time, mean_exec_time
    FROM pg_stat_statements
    WHERE query ILIKE ANY($1)
    ORDER BY calls DESC;
    """

    ACTIVITY_QUERY = """
    SELECT pid, usename, client_addr, application_name,
           state, query, query_start, wait_event_type
    FROM pg_stat_activity
    WHERE datname = current_database() AND state != 'idle';
    """
```

### Access Profile — автоматический baseline

```python
class AccessProfile:
    """Первые 7 дней — learning mode (наблюдает, не алертит).
    На каждую пару (user, table) строит профиль.
    Rolling window 30 дней — старые паттерны забываются."""

    # Пример профиля:
    # ("app_user", "customers"):
    #   daily_queries_avg: 48500
    #   daily_queries_stddev: 3200
    #   typical_hours: [8-17]
    #   typical_row_count: 1
    #   max_row_count_seen: 50
    #   columns_accessed: ["phone", "email", "full_name"]
    #   source_ips: ["10.0.1.5"]
```

### Anomaly Rules

| # | Правило | Trigger | Severity |
|---|---------|---------|----------|
| 1 | Новый источник доступа | Новый IP/user к таблице с PII | warning → critical для NCA 3-4 |
| 2 | Массовый SELECT | row_count > max_seen * 3 | critical для NCA 3-4, high для остальных |
| 3 | Нетипичное время | hour not in typical_hours | warning |
| 4 | Новые колонки | Впервые запрошена колонка с PII | high для NCA 3-4 |
| 5 | Частота запросов | daily > avg + 3σ | high |
| 6 | SELECT * с PII | SELECT * на таблицу с PII | high |
| 7 | Privilege escalation | GRANT/ALTER ROLE detected | critical |

### Risk Scoring

```python
def calculate_risk_score(anomaly) -> int:
    """Score 0-100 для каждой аномалии."""
    base_scores = {
        "new_accessor": 30, "mass_select": 50,
        "off_hours": 20, "new_column": 25,
        "frequency": 35, "wildcard_select": 40,
        "privilege_escalation": 70,
    }
    score = base_scores[anomaly.type]

    if anomaly.nca_level == 4: score *= 2.0
    if anomaly.nca_level == 3: score *= 1.5
    if anomaly.deviation > 10: score *= 1.5
    if anomaly.is_new_user: score *= 1.3
    if anomaly.concurrent_anomalies > 1:
        score *= 1 + (anomaly.concurrent_anomalies * 0.3)

    return min(int(score), 100)

# Score → действие:
# 0-30:   info → логируем
# 31-60:  warning → алерт в dashboard
# 61-80:  high → алерт + push DPO
# 81-100: critical → алерт + email DPO + рекомендация блокировки
```

### Alert Pipeline

```python
class AlertPipeline:
    """anomaly → deduplicate (15 min window) → score → route."""

    async def process(self, anomaly):
        if self.seen_recently(anomaly, window_minutes=15):
            return  # suppress duplicate

        score = calculate_risk_score(anomaly)
        event = MonitorEvent(severity=self.score_to_severity(score), ...)

        if score >= 81:
            await self.send_syslog(event)     # для SIEM клиента

        await self.sync.send_event(event)     # → cloud dashboard

        if not self.sync.is_connected:
            await self.cache.store_event(event)
            if score >= 81:
                await self.send_local_email(event)  # DPO напрямую
```

---

## 8. Compliance Engine

### Frameworks

**ECC-1:2018** (NCA Essential Cybersecurity Controls) — 108 контролей, ~35 автоматизируемых агентом:

| Домен | Примеры контролей | Auditor |
|-------|-------------------|---------|
| 2-2 Identity & Access | управление ролями, привилегиями | AccessAuditor |
| 2-3 Cryptography | шифрование at rest / in transit | EncryptionAuditor, NetworkAuditor |
| 2-4 Vulnerability Mgmt | CVE, версия СУБД | CVEAuditor |
| 2-6 Event Logging | audit log, pg_audit | ConfigAuditor |
| 2-8 Backup | наличие, свежесть, шифрование | BackupAuditor |

**PDPL** (نظام حماية البيانات الشخصية) — 43 статьи, ~18 автоматизируемых:

| Статья | Тема | Проверка |
|--------|------|----------|
| art-10 | Раскрытие данных | data_flow_monitor |
| art-14 | Защита данных | encryption + access auditors |
| art-19 | Уведомление о утечке | monitor pipeline active |
| art-22 | Оценка воздействия (DPIA) | discovery + classification complete |

**NCNICC-1:2025** — 65 контролей для частного сектора, ~25 автоматизируемых. Перекрывается с ECC, агент автоматически маппит дублирующиеся контроли.

### Compliance Scorer

```python
class ComplianceScorer:
    def calculate(self, scan_report, audit_results, framework):
        results = []
        for control_id, control in framework.CONTROLS.items():
            if control.check == "manual":
                results.append(ControlResult(
                    status="manual_review",
                    message="يتطلب مراجعة من مسؤول حماية البيانات",
                ))
                continue

            passed = evaluate(audit_results.get(control.check), control.pass_if)
            results.append(ControlResult(
                status="pass" if passed else "fail",
                evidence=audit_results.get(control.check),
                remediation_hint=control.remediation_hint if not passed else None,
            ))

        auto = [r for r in results if r.status != "manual_review"]
        passed = sum(1 for r in auto if r.status == "pass")

        return ComplianceScore(
            score_percent=round(passed / len(auto) * 100, 1),
            passed=passed,
            failed=len(auto) - passed,
            manual=len(results) - len(auto),
        )
```

### Dashboard отображение

1. **Gauge chart** — общий compliance %
2. **Framework breakdown** — ECC / PDPL / NCNICC по отдельности
3. **Trend** — изменение score за 30 дней
4. **Top failures** — непройденные контроли + рекомендации
5. **Manual review queue** — что DPO нужно проверить руками

---

## 9. Remediation Engine

### Принцип

Агент НИКОГДА не применяет исправления автоматически. Всегда: предложить → DPO подтверждает в dashboard → агент выполняет.

### Типы ремедиаций

| Уровень | Тип | Риск | Примеры |
|---------|-----|------|---------|
| 1 | Конфигурация | Низкий | Включить SSL, audit log, password policy |
| 2 | Доступ | Средний | REVOKE, включить RLS, удалить default accounts |
| 3 | Шифрование | Высокий | Column encryption (генерирует SQL-скрипт, НЕ выполняет сам) |
| 4 | Только рекомендация | — | Network isolation, backup encryption, version upgrade |

### Pipeline

```
Агент находит проблему (audit finding)
    → RemediationEngine.propose(finding)
        → Генерирует план: steps[] + rollback_steps[]
        → Dry-run (для уровней 1-2)
        → Отправляет RemediationRequest в cloud
    → Dashboard: карточка "Предложение исправления"
        → DPO видит: что, зачем, SQL, dry-run результат, rollback план
        → DPO подтверждает (MFA для critical) или отклоняет
    → RemediationEngine.execute(approved_request)
        → Snapshot before
        → Выполнение steps[] (отдельные credentials)
        → Верификация: after == expected?
            → Да: success
            → Нет: автоматический rollback
        → Отправляет RemediationResult в cloud
```

### Safety rules

1. Отдельные DB credentials для remediation (не те что для чтения)
2. Каждое действие логируется ДО и ПОСЛЕ
3. Rollback план генерируется ПЕРЕД выполнением
4. Таймаут: если DPO не подтвердил за 72 часа — reminder
5. Критические действия требуют MFA подтверждение DPO
6. Максимум 1 remediation за раз — не батчить

---

## Связь с Backend API

Агент отправляет данные через `agent_api/`:

| Endpoint | Метод | Данные | Фаза |
|----------|-------|--------|------|
| `/agent-api/v1/token` | POST | API key → JWT | Все |
| `/agent-api/v1/reports/scan` | POST | ScanReport | 1 |
| `/agent-api/v1/reports/compliance` | POST | ComplianceReport | 2 |
| `/agent-api/v1/events` | POST | MonitorEvent[] | 3 |
| `/agent-api/v1/remediation/propose` | POST | RemediationRequest | 4 |
| `/agent-api/v1/remediation/pending` | GET | — | 4 |
| `/agent-api/v1/remediation/approve` | POST | approval + MFA | 4 |
| `/agent-api/v1/remediation/result` | POST | RemediationResult | 4 |
| `/agent-api/v1/heartbeat` | POST | status, uptime, last_scan | Все |
