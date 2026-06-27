from pydantic import BaseModel, Field


class PolicyGenerateRequest(BaseModel):
    policy_type: str = Field(pattern="^(privacy|consent|retention|incident|employee)$")
    company_name: str = Field(min_length=1, max_length=255)
    sector: str = Field(default="عام", max_length=100)
    data_categories: list[str] = Field(default_factory=list)


class PolicyGenerateResponse(BaseModel):
    title: str
    language: str = "ar"
    content: str
