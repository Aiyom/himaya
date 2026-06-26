from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent_api.auth import create_agent_jwt, decode_agent_jwt, hash_agent_api_key
from app.agent_api.models import AgentKey
from app.agent_api.schemas import AgentTokenRequest, ScanReport
from app.core.database import get_public_schema_session
from app.core.exceptions import AuthenticationError
from app.core.responses import api_response
from app.modules.tenants.models import Tenant

router = APIRouter(prefix="/agent-api/v1", tags=["agent"])
_bearer = HTTPBearer(auto_error=False)


async def get_current_agent(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> dict:
    if not credentials:
        raise AuthenticationError("Agent token required")
    try:
        payload = decode_agent_jwt(credentials.credentials)
    except ValueError:
        raise AuthenticationError("Invalid or expired agent token")
    return {
        "agent_id": payload["sub"],
        "tenant_schema": payload["tenant"],
    }


@router.post("/token")
async def exchange_token(
    request: AgentTokenRequest,
    session: AsyncSession = Depends(get_public_schema_session),
):
    key_hash = hash_agent_api_key(request.api_key)
    result = await session.execute(
        select(AgentKey, Tenant)
        .join(Tenant, Tenant.id == AgentKey.tenant_id)
        .where(
            AgentKey.key_hash == key_hash,
            AgentKey.is_active.is_(True),
            Tenant.is_active.is_(True),
        )
    )
    row = result.one_or_none()
    if row is None:
        raise AuthenticationError("Invalid agent API key")

    agent_key, tenant = row
    agent_key.last_used_at = datetime.now(UTC)
    await session.commit()

    access_token = create_agent_jwt(agent_id=str(agent_key.id), tenant_schema=tenant.schema_name)
    return api_response(
        data={
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": 15 * 60,
        }
    )


@router.post("/scans")
async def submit_scan_report(
    report: ScanReport,
    current_agent: dict = Depends(get_current_agent),
):
    return api_response(
        data={
            "message": "Scan report accepted",
            "agent_id": current_agent["agent_id"],
            "tenant_schema": current_agent["tenant_schema"],
            "scan_id": report.scan_id,
            "findings_count": len(report.findings),
        }
    )
