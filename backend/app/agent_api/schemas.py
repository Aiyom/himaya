from typing import Literal

from pydantic import BaseModel, Field, model_validator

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
    confidence: float = Field(default=1.0, ge=0, le=1)
    sample_detected: bool = False


class AgentPIIDetection(BaseModel):
    pii_type: str = Field(max_length=50)
    detector: str = Field(max_length=100)
    confidence: float = Field(ge=0, le=1)
    match_count: int = Field(ge=0)
    sample_match_rate: float = Field(ge=0, le=1)
    nca_level: int = Field(ge=1, le=4)
    nca_category: str = Field(max_length=255)


class AgentColumnScan(BaseModel):
    column_name: str = Field(max_length=255)
    data_type: str = Field(max_length=100)
    pii_types: list[AgentPIIDetection] = Field(default_factory=list, max_length=32)


class AgentTableScan(BaseModel):
    schema_name: str = Field(max_length=255)
    table_name: str = Field(max_length=255)
    row_count: int = Field(ge=0)
    columns: list[AgentColumnScan] = Field(default_factory=list, max_length=1000)


class AgentScanSummary(BaseModel):
    total_tables: int = Field(ge=0)
    total_columns: int = Field(ge=0)
    pii_columns_found: int = Field(ge=0)
    by_nca_level: dict[int, int]
    by_pii_type: dict[str, int]
    high_risk_tables: list[str] = Field(max_length=1000)


class ScanReport(BaseModel):
    agent_id: str
    scan_id: str | None = None
    source_type: str | None = Field(default=None, max_length=50)
    source_name: str | None = Field(default=None, max_length=255)
    findings: list[ScanReportItem] = Field(default_factory=list, max_length=10000)
    hmac_signature: str = ""
    timestamp: str | None = None
    database_type: str | None = Field(default=None, max_length=50)
    database_version: str | None = Field(default=None, max_length=255)
    tables: list[AgentTableScan] = Field(default_factory=list, max_length=5000)
    summary: AgentScanSummary | None = None
    signature: str = ""

    @model_validator(mode="after")
    def validate_report_shape(self):
        if self.tables and not self.database_type:
            raise ValueError("database_type is required for nested agent reports")
        return self


class AuditFindingPayload(BaseModel):
    auditor: str = Field(max_length=50)
    check_name: str = Field(max_length=100)
    status: Literal["pass", "fail", "info", "error", "manual"]
    severity: str = Field(max_length=30)
    detail: str = Field(max_length=2000)
    evidence: dict = Field(default_factory=dict)
    controls: list[str] = Field(default_factory=list, max_length=100)


class FrameworkScorePayload(BaseModel):
    framework: str = Field(max_length=100)
    total_controls: int = Field(ge=0)
    automatable: int = Field(ge=0)
    manual: int = Field(ge=0)
    passed: int = Field(ge=0)
    failed: int = Field(ge=0)
    score_percent: float = Field(ge=0, le=100)


class ComplianceReportPayload(BaseModel):
    agent_id: str
    timestamp: str
    frameworks: list[FrameworkScorePayload] = Field(max_length=20)
    audit_findings: list[AuditFindingPayload] = Field(max_length=1000)
    control_results: list[dict] = Field(default_factory=list, max_length=5000)
    top_risks: list[dict] = Field(default_factory=list, max_length=1000)
    recommendations: list[dict] = Field(default_factory=list, max_length=1000)
    delta: dict = Field(default_factory=dict)
    signature: str = ""


class MonitorEventPayload(BaseModel):
    agent_id: str
    timestamp: str
    event_type: str = Field(max_length=100)
    severity: str = Field(max_length=30)
    risk_score: int = Field(ge=0, le=100)
    details: dict = Field(default_factory=dict)
    related_controls: list[str] = Field(default_factory=list, max_length=100)
    recommended_action: str = Field(default="Review and investigate", max_length=2000)
    signature: str = ""


class HeartbeatPayload(BaseModel):
    agent_id: str
    timestamp: str
    metrics: dict = Field(default_factory=dict)


class RemediationStepPayload(BaseModel):
    description: str = Field(max_length=500)
    sql: str = Field(max_length=4000)


class RemediationRequestPayload(BaseModel):
    id: str
    agent_id: str
    finding: AuditFindingPayload
    remediation_type: str = Field(max_length=100)
    risk_level: int = Field(ge=1, le=4)
    steps: list[RemediationStepPayload] = Field(max_length=20)
    rollback_steps: list[RemediationStepPayload] = Field(max_length=20)
    dry_run_result: str | None = Field(default=None, max_length=4000)
    impact: str = Field(max_length=2000)
    downtime_estimate: str = Field(max_length=255)
    expected_after: str = Field(max_length=2000)
    status: Literal["pending_approval"]
    created_at: str
    expires_at: str
    approved_by: str | None = None
    approved_at: str | None = None


class RemediationResultPayload(BaseModel):
    request_id: str
    status: Literal["success", "failed", "rolled_back", "rollback_failed"]
    before: dict = Field(default_factory=dict)
    after: dict = Field(default_factory=dict)
    error: str | None = Field(default=None, max_length=4000)
    executed_at: str
    signature: str = ""
