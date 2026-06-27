from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent_api.auth import (
    create_agent_jwt,
    decode_agent_jwt,
    hash_agent_api_key,
    verify_agent_signature,
)
from app.agent_api.models import AgentKey
from app.agent_api.report_models import RemediationRequestRecord
from app.agent_api.report_service import (
    store_compliance_report,
    store_heartbeat,
    store_monitor_event,
    store_remediation_request,
    store_remediation_result,
)
from app.agent_api.schemas import (
    AgentTokenRequest,
    ComplianceReportPayload,
    HeartbeatPayload,
    MonitorEventPayload,
    RemediationRequestPayload,
    RemediationResultPayload,
    ScanReport,
)
from app.core.database import get_public_schema_session
from app.core.exceptions import AuthenticationError
from app.core.responses import api_response
from app.modules.discovery.service import store_scan_report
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
        "signing_key_hash": payload.get("signing_key_hash"),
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

    access_token = create_agent_jwt(
        agent_id=str(agent_key.id),
        tenant_schema=tenant.schema_name,
        signing_key_hash=agent_key.key_hash,
    )
    return api_response(
        data={
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": 15 * 60,
        }
    )


@router.post("/scans")
async def submit_scan_report(
    request: Request,
    report: ScanReport,
    signature: str | None = Header(default=None, alias="X-Himaya-Signature"),
    session: AsyncSession = Depends(get_public_schema_session),
    current_agent: dict = Depends(get_current_agent),
):
    signing_key_hash = current_agent.get("signing_key_hash")
    if not signature or not signing_key_hash or not verify_agent_signature(
        await request.body(),
        signature,
        signing_key_hash,
    ):
        raise AuthenticationError("Invalid report signature")
    try:
        record = await store_scan_report(
            session,
            report,
            tenant_schema=current_agent["tenant_schema"],
            agent_id=current_agent["agent_id"],
            hmac_signature=signature,
        )
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    return api_response(
        data={
            "message": "Scan report accepted",
            "agent_id": current_agent["agent_id"],
            "tenant_schema": current_agent["tenant_schema"],
            "scan_id": record.scan_id,
            "findings_count": len(report.findings)
            + sum(len(column.pii_types) for table in report.tables for column in table.columns),
        }
    )


def _require_valid_signature(
    body: bytes,
    signature: str | None,
    current_agent: dict,
) -> None:
    signing_key_hash = current_agent.get("signing_key_hash")
    if not signature or not signing_key_hash or not verify_agent_signature(
        body,
        signature,
        signing_key_hash,
    ):
        raise AuthenticationError("Invalid report signature")


@router.post("/reports/compliance")
async def submit_compliance_report(
    request: Request,
    report: ComplianceReportPayload,
    signature: str | None = Header(default=None, alias="X-Himaya-Signature"),
    session: AsyncSession = Depends(get_public_schema_session),
    current_agent: dict = Depends(get_current_agent),
):
    _require_valid_signature(await request.body(), signature, current_agent)
    try:
        record = await store_compliance_report(
            session,
            report,
            tenant_schema=current_agent["tenant_schema"],
            agent_id=current_agent["agent_id"],
            signature=signature or "",
        )
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    return api_response(
        data={
            "message": "Compliance report accepted",
            "report_id": str(record.id),
            "findings_count": len(report.audit_findings),
        }
    )


@router.post("/events")
async def submit_monitor_event(
    request: Request,
    event: MonitorEventPayload,
    signature: str | None = Header(default=None, alias="X-Himaya-Signature"),
    session: AsyncSession = Depends(get_public_schema_session),
    current_agent: dict = Depends(get_current_agent),
):
    _require_valid_signature(await request.body(), signature, current_agent)
    record = await store_monitor_event(
        session,
        event,
        tenant_schema=current_agent["tenant_schema"],
        agent_id=current_agent["agent_id"],
    )
    await session.commit()
    return api_response(data={"message": "Event accepted", "event_id": str(record.id)})


@router.post("/heartbeat")
async def submit_heartbeat(
    request: Request,
    heartbeat: HeartbeatPayload,
    signature: str | None = Header(default=None, alias="X-Himaya-Signature"),
    session: AsyncSession = Depends(get_public_schema_session),
    current_agent: dict = Depends(get_current_agent),
):
    _require_valid_signature(await request.body(), signature, current_agent)
    record = await store_heartbeat(
        session,
        heartbeat,
        tenant_schema=current_agent["tenant_schema"],
        agent_id=current_agent["agent_id"],
    )
    await session.commit()
    return api_response(data={"message": "Heartbeat accepted", "heartbeat_id": str(record.id)})


@router.post("/remediation/propose")
async def submit_remediation_request(
    request: Request,
    payload: RemediationRequestPayload,
    signature: str | None = Header(default=None, alias="X-Himaya-Signature"),
    session: AsyncSession = Depends(get_public_schema_session),
    current_agent: dict = Depends(get_current_agent),
):
    _require_valid_signature(await request.body(), signature, current_agent)
    record = await store_remediation_request(
        session, payload, current_agent["tenant_schema"], current_agent["agent_id"]
    )
    await session.commit()
    return api_response(data={"request_id": str(record.id), "status": record.status})


@router.get("/remediation/approved")
async def get_approved_remediations(
    session: AsyncSession = Depends(get_public_schema_session),
    current_agent: dict = Depends(get_current_agent),
):
    records = (
        await session.execute(
            select(RemediationRequestRecord).where(
                RemediationRequestRecord.tenant_schema == current_agent["tenant_schema"],
                RemediationRequestRecord.agent_id == current_agent["agent_id"],
                RemediationRequestRecord.status == "approved",
                RemediationRequestRecord.expires_at > datetime.now(UTC),
            )
        )
    ).scalars().all()
    return api_response(
        data=[
            {
                "id": str(record.id),
                "finding": record.finding,
                "remediation_type": record.remediation_type,
                "risk_level": record.risk_level,
                "steps": record.steps,
                "rollback_steps": record.rollback_steps,
                "impact": record.impact,
                "downtime_estimate": record.downtime_estimate,
                "expected_after": record.expected_after,
                "expires_at": record.expires_at.isoformat(),
            }
            for record in records
        ]
    )


@router.post("/remediation/result")
async def submit_remediation_result(
    request: Request,
    payload: RemediationResultPayload,
    signature: str | None = Header(default=None, alias="X-Himaya-Signature"),
    session: AsyncSession = Depends(get_public_schema_session),
    current_agent: dict = Depends(get_current_agent),
):
    _require_valid_signature(await request.body(), signature, current_agent)
    record = await store_remediation_result(
        session, payload, current_agent["tenant_schema"], current_agent["agent_id"]
    )
    await session.commit()
    return api_response(data={"request_id": str(record.id), "status": record.status})
