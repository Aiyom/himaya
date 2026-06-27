"""add audit_log and generated_policies tables

Revision ID: 20260628_0005
Revises: 20260627_0004
Create Date: 2026-06-28
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260628_0005"
down_revision: str | None = "20260627_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "audit_log",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("resource_type", sa.String(50), nullable=False),
        sa.Column("resource_id", sa.String(36), nullable=True),
        sa.Column("ip_address", sa.String(45), nullable=False),
        sa.Column("details", postgresql.JSONB(), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        schema="public",
    )
    op.create_index("ix_audit_log_user_id", "audit_log", ["user_id"], schema="public")
    op.create_index("ix_audit_log_action", "audit_log", ["action"], schema="public")
    op.create_index("ix_audit_log_timestamp", "audit_log", ["timestamp"], schema="public")

    op.create_table(
        "generated_policies",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_schema", sa.String(64), nullable=False),
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("policy_type", sa.String(50), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("company_name", sa.String(255), nullable=False),
        sa.Column("sector", sa.String(100), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("source", sa.String(20), nullable=False, server_default="template"),
        sa.Column("language", sa.String(5), nullable=False, server_default="ar"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        schema="public",
    )
    op.create_index("ix_generated_policies_tenant_schema", "generated_policies", ["tenant_schema"], schema="public")
    op.create_index("ix_generated_policies_user_id", "generated_policies", ["user_id"], schema="public")


def downgrade() -> None:
    op.drop_table("generated_policies", schema="public")
    op.drop_table("audit_log", schema="public")
