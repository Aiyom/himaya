"""add remediation approval workflow

Revision ID: 20260627_0004
Revises: 20260627_0003
Create Date: 2026-06-27
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260627_0004"
down_revision: str | None = "20260627_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "remediation_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("agent_id", sa.String(64), nullable=False),
        sa.Column("tenant_schema", sa.String(63), nullable=False),
        sa.Column("finding", postgresql.JSONB(), nullable=False),
        sa.Column("finding_check_name", sa.String(100), nullable=False),
        sa.Column("remediation_type", sa.String(100), nullable=False),
        sa.Column("risk_level", sa.Integer(), nullable=False),
        sa.Column("steps", postgresql.JSONB(), nullable=False),
        sa.Column("rollback_steps", postgresql.JSONB(), nullable=False),
        sa.Column("dry_run_result", sa.Text(), nullable=True),
        sa.Column("impact", sa.Text(), nullable=False),
        sa.Column("downtime_estimate", sa.String(255), nullable=False),
        sa.Column("expected_after", sa.Text(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("approved_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("execution_result", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        schema="public",
    )
    op.create_index(
        "ix_remediation_tenant_status",
        "remediation_requests",
        ["tenant_schema", "status"],
        schema="public",
    )


def downgrade() -> None:
    op.drop_table("remediation_requests", schema="public")
