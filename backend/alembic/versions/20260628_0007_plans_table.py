"""create plans table with seed data

Revision ID: 20260628_0007
Revises: 20260628_0006
Create Date: 2026-06-28
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "20260628_0007"
down_revision: str | None = "20260628_0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "plans",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("key", sa.String(50), unique=True, nullable=False, index=True),
        sa.Column("name_ar", sa.String(100), server_default="", nullable=False),
        sa.Column("name_en", sa.String(100), server_default="", nullable=False),
        sa.Column("name_ru", sa.String(100), server_default="", nullable=False),
        sa.Column("color", sa.String(20), server_default="#64748b", nullable=False),
        sa.Column("monthly_price", sa.Integer(), nullable=True),
        sa.Column("yearly_price", sa.Integer(), nullable=True),
        sa.Column("max_agents", sa.Integer(), server_default="1", nullable=False),
        sa.Column("max_users", sa.Integer(), server_default="2", nullable=False),
        sa.Column("max_databases", sa.Integer(), server_default="1", nullable=False),
        sa.Column("features", JSONB(), server_default="[]", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("sort_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        schema="public",
    )

    plans = sa.table(
        "plans",
        sa.column("key", sa.String),
        sa.column("name_ar", sa.String),
        sa.column("name_en", sa.String),
        sa.column("name_ru", sa.String),
        sa.column("color", sa.String),
        sa.column("monthly_price", sa.Integer),
        sa.column("yearly_price", sa.Integer),
        sa.column("max_agents", sa.Integer),
        sa.column("max_users", sa.Integer),
        sa.column("max_databases", sa.Integer),
        sa.column("features", JSONB),
        sa.column("sort_order", sa.Integer),
        schema="public",
    )

    op.bulk_insert(plans, [
        {
            "key": "demo",
            "name_ar": "تجريبي", "name_en": "Demo", "name_ru": "Демо",
            "color": "#64748b",
            "monthly_price": 0, "yearly_price": 0,
            "max_agents": 1, "max_users": 2, "max_databases": 1,
            "features": ["pii_scan", "basic_report"],
            "sort_order": 0,
        },
        {
            "key": "starter",
            "name_ar": "أساسي", "name_en": "Starter", "name_ru": "Стартовый",
            "color": "#3b82f6",
            "monthly_price": 2500, "yearly_price": 25000,
            "max_agents": 3, "max_users": 10, "max_databases": 5,
            "features": ["pii_scan", "security_audit", "policy_generator", "email_alerts"],
            "sort_order": 1,
        },
        {
            "key": "professional",
            "name_ar": "احترافي", "name_en": "Professional", "name_ru": "Профессиональный",
            "color": "#06b6d4",
            "monthly_price": 7500, "yearly_price": 75000,
            "max_agents": 10, "max_users": 50, "max_databases": 20,
            "features": ["pii_scan", "security_audit", "policy_generator", "auto_remediation", "ropa", "email_alerts", "slack_integration"],
            "sort_order": 2,
        },
        {
            "key": "enterprise",
            "name_ar": "مؤسسي", "name_en": "Enterprise", "name_ru": "Корпоративный",
            "color": "#8b5cf6",
            "monthly_price": None, "yearly_price": None,
            "max_agents": -1, "max_users": -1, "max_databases": -1,
            "features": ["pii_scan", "security_audit", "policy_generator", "auto_remediation", "ropa", "email_alerts", "slack_integration", "dedicated_support", "custom_integration", "sla"],
            "sort_order": 3,
        },
    ])


def downgrade() -> None:
    op.drop_table("plans", schema="public")
