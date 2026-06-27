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
    audit_findings: list[AuditFinding]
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
