from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_public_schema_session
from app.core.dependencies import get_current_user
from app.core.responses import api_response
from app.modules.ropa.models import ProcessingActivity
from app.modules.ropa.schemas import ProcessingActivityCreate, ProcessingActivityResponse

router = APIRouter(prefix="/api/v1/ropa", tags=["ropa"])


@router.get("/activities")
async def list_activities(
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    rows = (
        await session.execute(
            select(ProcessingActivity).where(ProcessingActivity.tenant_schema == current_user["tenant_schema"])
        )
    ).scalars().all()
    data = [ProcessingActivityResponse.model_validate(row, from_attributes=True).model_dump(mode="json") for row in rows]
    return api_response(data=data)


@router.post("/activities")
async def create_activity(
    request: ProcessingActivityCreate,
    session: AsyncSession = Depends(get_public_schema_session),
    current_user: dict = Depends(get_current_user),
):
    row = ProcessingActivity(tenant_schema=current_user["tenant_schema"], **request.model_dump())
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return api_response(data=ProcessingActivityResponse.model_validate(row, from_attributes=True).model_dump(mode="json"))
