"""notification channels table

Revision ID: 20260628_0008
Revises: 20260628_0007
Create Date: 2026-06-28
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "20260628_0008"
down_revision: str | None = "20260628_0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "notification_channels",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("tenant_id", sa.Uuid(), nullable=False, index=True),
        sa.Column("channel_type", sa.String(20), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        # email settings
        sa.Column("smtp_host", sa.String(255), nullable=True),
        sa.Column("smtp_port", sa.Integer(), nullable=True),
        sa.Column("smtp_user", sa.String(255), nullable=True),
        sa.Column("smtp_password", sa.Text(), nullable=True),
        sa.Column("smtp_use_tls", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("from_email", sa.String(255), nullable=True),
        sa.Column("recipients", JSONB(), nullable=True),
        # slack settings
        sa.Column("slack_webhook_url", sa.Text(), nullable=True),
        sa.Column("slack_channel", sa.String(100), nullable=True),
        # event toggles
        sa.Column("on_scan_complete", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("on_critical_finding", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("on_audit_alert", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("on_remediation_request", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        # timestamps
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("tenant_id", "channel_type", name="uq_tenant_channel"),
        schema="public",
    )


def downgrade() -> None:
    op.drop_table("notification_channels", schema="public")
