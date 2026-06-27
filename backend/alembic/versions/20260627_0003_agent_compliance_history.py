"""add agent compliance history

Revision ID: 20260627_0003
Revises: 20260627_0002
Create Date: 2026-06-27
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260627_0003"
down_revision: str | None = "20260627_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "agent_keys",
        sa.Column("last_heartbeat_at", sa.DateTime(timezone=True), nullable=True),
        schema="public",
    )
    op.add_column(
        "agent_keys",
        sa.Column("last_scan_at", sa.DateTime(timezone=True), nullable=True),
        schema="public",
    )
    op.create_table(
        "compliance_reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("agent_id", sa.String(64), nullable=False),
        sa.Column("tenant_schema", sa.String(63), nullable=False),
        sa.Column("framework_scores", postgresql.JSONB(), nullable=False),
        sa.Column("score_percent", sa.Float(), nullable=False),
        sa.Column("passed_controls", sa.Integer(), nullable=False),
        sa.Column("failed_controls", sa.Integer(), nullable=False),
        sa.Column("manual_controls", sa.Integer(), nullable=False),
        sa.Column("hmac_signature", sa.String(128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        schema="public",
    )
    op.create_index(
        "ix_compliance_reports_tenant_created",
        "compliance_reports",
        ["tenant_schema", "created_at"],
        schema="public",
    )
    op.create_table(
        "audit_findings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("compliance_report_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("public.compliance_reports.id"), nullable=False),
        sa.Column("auditor", sa.String(50), nullable=False),
        sa.Column("check_name", sa.String(100), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("severity", sa.String(30), nullable=False),
        sa.Column("detail", sa.Text(), nullable=False),
        sa.Column("evidence", postgresql.JSONB(), nullable=False),
        sa.Column("controls", postgresql.JSONB(), nullable=False),
        schema="public",
    )
    op.create_index(
        "ix_audit_findings_report_id",
        "audit_findings",
        ["compliance_report_id"],
        schema="public",
    )
    op.create_table(
        "agent_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("agent_id", sa.String(64), nullable=False),
        sa.Column("tenant_schema", sa.String(63), nullable=False),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column("severity", sa.String(30), nullable=False),
        sa.Column("risk_score", sa.Integer(), nullable=False),
        sa.Column("details", postgresql.JSONB(), nullable=False),
        sa.Column("related_controls", postgresql.JSONB(), nullable=False),
        sa.Column("recommended_action", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        schema="public",
    )
    op.create_table(
        "agent_heartbeats",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("agent_id", sa.String(64), nullable=False),
        sa.Column("tenant_schema", sa.String(63), nullable=False),
        sa.Column("metrics", postgresql.JSONB(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        schema="public",
    )
    op.create_index(
        "ix_agent_heartbeats_tenant_created",
        "agent_heartbeats",
        ["tenant_schema", "created_at"],
        schema="public",
    )


def downgrade() -> None:
    op.drop_table("agent_heartbeats", schema="public")
    op.drop_table("agent_events", schema="public")
    op.drop_table("audit_findings", schema="public")
    op.drop_table("compliance_reports", schema="public")
    op.drop_column("agent_keys", "last_scan_at", schema="public")
    op.drop_column("agent_keys", "last_heartbeat_at", schema="public")
