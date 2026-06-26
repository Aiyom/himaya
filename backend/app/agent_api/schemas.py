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
