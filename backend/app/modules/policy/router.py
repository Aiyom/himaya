import uuid

from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_public_schema_session
from app.core.dependencies import get_current_user
from app.core.exceptions import NotFoundError
from app.core.responses import api_response
from app.modules.audit.service import log_audit
from app.modules.discovery.service import get_latest_discovery
from app.modules.policy.models import GeneratedPolicy
from app.modules.policy.schemas import PolicyGenerateRequest, PolicyHistoryItem
from app.modules.policy.export import export_docx, export_txt
from app.modules.policy.service import generate_policy_llm

router = APIRouter(prefix="/api/v1/policy", tags=["policy"])


@router.post("/generate")
async def generate(
    request: PolicyGenerateRequest,
    req: Request,
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_public_schema_session),
):
    discovery = await get_latest_discovery(session, tenant_schema=current_user["tenant_schema"])
    result = await generate_policy_llm(
        request.policy_type, request.company_name, request.sector,
        request.data_categories, discovery_summary=discovery,
    )

    record = GeneratedPolicy(
        tenant_schema=current_user["tenant_schema"],
        user_id=current_user["user_id"],
        policy_type=request.policy_type,
        title=result["title"],
        company_name=request.company_name,
        sector=request.sector,
        content=result["content"],
        source=result.get("source", "template"),
    )
    session.add(record)

    ip = req.client.host if req.client else "unknown"
    await log_audit(
        session, current_user["user_id"], "generate_policy", "policy", ip,
        resource_id=str(record.id),
        details={"policy_type": request.policy_type, "source": result.get("source")},
    )
    await session.commit()
    await session.refresh(record)
    return api_response(data={**result, "id": str(record.id)})


@router.get("/history")
async def history(
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_public_schema_session),
):
    rows = (
        await session.execute(
            select(GeneratedPolicy)
            .where(GeneratedPolicy.tenant_schema == current_user["tenant_schema"])
            .order_by(GeneratedPolicy.created_at.desc())
            .limit(50)
        )
    ).scalars().all()
    data = [PolicyHistoryItem.model_validate(row, from_attributes=True).model_dump(mode="json") for row in rows]
    return api_response(data=data)


@router.get("/history/{policy_id}")
async def get_policy(
    policy_id: str,
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_public_schema_session),
):
    result = await session.execute(
        select(GeneratedPolicy).where(
            GeneratedPolicy.id == uuid.UUID(policy_id),
            GeneratedPolicy.tenant_schema == current_user["tenant_schema"],
        )
    )
    record = result.scalar_one_or_none()
    if record is None:
        raise NotFoundError("Policy not found")
    return api_response(data={
        "id": str(record.id),
        "title": record.title,
        "content": record.content,
        "policy_type": record.policy_type,
        "company_name": record.company_name,
        "sector": record.sector,
        "source": record.source,
        "language": record.language,
        "created_at": record.created_at.isoformat(),
    })


@router.get("/history/{policy_id}/export")
async def export_policy(
    policy_id: str,
    fmt: str = "docx",
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_public_schema_session),
):
    result = await session.execute(
        select(GeneratedPolicy).where(
            GeneratedPolicy.id == uuid.UUID(policy_id),
            GeneratedPolicy.tenant_schema == current_user["tenant_schema"],
        )
    )
    record = result.scalar_one_or_none()
    if record is None:
        raise NotFoundError("Policy not found")

    filename = f"{record.title}.{fmt}"
    if fmt == "docx":
        data = export_docx(record.title, record.content, record.company_name)
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    else:
        data = export_txt(record.title, record.content)
        media_type = "text/plain; charset=utf-8"

    return Response(
        content=data,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
