"""add operational PDPL workflow tables

Revision ID: 20260708_0012
Revises: 20260708_0011
"""
from collections.abc import Sequence
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "20260708_0012"
down_revision: str | None = "20260708_0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _common():
    return [
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_schema", sa.String(63), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    ]


def upgrade() -> None:
    op.create_table("dsr_requests", *_common(), sa.Column("request_type", sa.String(30), nullable=False), sa.Column("subject_name", sa.String(255), nullable=False), sa.Column("subject_email", sa.String(255), nullable=False), sa.Column("status", sa.String(30), nullable=False, server_default="received"), sa.Column("identity_verified", sa.Boolean(), nullable=False, server_default=sa.false()), sa.Column("due_at", sa.DateTime(timezone=True), nullable=False), sa.Column("details", JSONB(), nullable=False, server_default="{}"), schema="public")
    op.create_table("consent_records", *_common(), sa.Column("subject_ref", sa.String(255), nullable=False), sa.Column("purpose", sa.String(500), nullable=False), sa.Column("policy_version", sa.String(100), nullable=False), sa.Column("status", sa.String(20), nullable=False, server_default="granted"), sa.Column("evidence", JSONB(), nullable=False, server_default="{}"), sa.Column("granted_at", sa.DateTime(timezone=True)), sa.Column("withdrawn_at", sa.DateTime(timezone=True)), schema="public")
    op.create_table("privacy_incidents", *_common(), sa.Column("title", sa.String(255), nullable=False), sa.Column("severity", sa.String(20), nullable=False), sa.Column("status", sa.String(30), nullable=False, server_default="open"), sa.Column("discovered_at", sa.DateTime(timezone=True), nullable=False), sa.Column("notification_due_at", sa.DateTime(timezone=True), nullable=False), sa.Column("authority_notified_at", sa.DateTime(timezone=True)), sa.Column("subjects_notified_at", sa.DateTime(timezone=True)), sa.Column("details", JSONB(), nullable=False, server_default="{}"), schema="public")
    op.create_table("retention_tasks", *_common(), sa.Column("data_category", sa.String(255), nullable=False), sa.Column("target_system", sa.String(255), nullable=False), sa.Column("action", sa.String(30), nullable=False), sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False), sa.Column("status", sa.String(30), nullable=False, server_default="scheduled"), sa.Column("legal_hold", sa.Boolean(), nullable=False, server_default=sa.false()), sa.Column("evidence", JSONB(), nullable=False, server_default="{}"), schema="public")
    op.create_table("vendor_assessments", *_common(), sa.Column("vendor_name", sa.String(255), nullable=False), sa.Column("risk_score", sa.Integer(), nullable=False, server_default="0"), sa.Column("status", sa.String(30), nullable=False, server_default="draft"), sa.Column("cross_border", sa.Boolean(), nullable=False, server_default=sa.false()), sa.Column("transfer_country", sa.String(100)), sa.Column("safeguards", sa.Text()), sa.Column("answers", JSONB(), nullable=False, server_default="{}"), schema="public")


def downgrade() -> None:
    for table in ("vendor_assessments", "retention_tasks", "privacy_incidents", "consent_records", "dsr_requests"):
        op.drop_table(table, schema="public")
