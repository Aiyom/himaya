import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.admin.plan_models import Plan

PLAN_FIELDS = {
    "key", "name_ar", "name_en", "name_ru", "color",
    "monthly_price", "yearly_price",
    "max_agents", "max_users", "max_databases",
    "features", "is_active", "sort_order",
}


def _serialize(plan: Plan) -> dict:
    return {
        "id": str(plan.id),
        "key": plan.key,
        "name_ar": plan.name_ar,
        "name_en": plan.name_en,
        "name_ru": plan.name_ru,
        "color": plan.color,
        "monthly_price": plan.monthly_price,
        "yearly_price": plan.yearly_price,
        "max_agents": plan.max_agents,
        "max_users": plan.max_users,
        "max_databases": plan.max_databases,
        "features": plan.features,
        "is_active": plan.is_active,
        "sort_order": plan.sort_order,
    }


async def get_plans(session: AsyncSession) -> list[dict]:
    result = await session.execute(
        select(Plan).order_by(Plan.sort_order)
    )
    return [_serialize(p) for p in result.scalars().all()]


async def update_plan(
    session: AsyncSession, plan_id: uuid.UUID, data: dict
) -> dict | None:
    plan = await session.get(Plan, plan_id)
    if plan is None:
        return None
    for key, value in data.items():
        if key in PLAN_FIELDS:
            setattr(plan, key, value)
    await session.commit()
    await session.refresh(plan)
    return _serialize(plan)
