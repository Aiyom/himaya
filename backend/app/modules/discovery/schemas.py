from pydantic import BaseModel


class DiscoveryFinding(BaseModel):
    table_name: str
    column_name: str
    pii_type: str
    count: int
    nca_level: int
    confidence: float = 1.0
    sample_detected: bool = False


class DiscoveryTable(BaseModel):
    table_name: str
    row_count: int = 0
    findings: list[DiscoveryFinding]


class DiscoveryLatestResponse(BaseModel):
    scan_id: str | None
    source_type: str | None
    source_name: str | None
    findings_count: int
    tables: list[DiscoveryTable]


class DashboardStats(BaseModel):
    total_scans: int
    pii_found: int
    compliance_score: float
    agents_connected: int
    high_risk_findings: int
