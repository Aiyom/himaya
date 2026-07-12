"""agent event investigation workflow

Revision ID: 20260712_0013
Revises: 20260708_0012
Create Date: 2026-07-12 00:00:00.000000
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20260712_0013"
down_revision = "20260708_0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("agent_events", sa.Column("status", sa.String(length=30), nullable=False, server_default="new"), schema="public")
    op.add_column("agent_events", sa.Column("assignee_id", postgresql.UUID(as_uuid=True), nullable=True), schema="public")
    op.add_column("agent_events", sa.Column("resolution", sa.String(length=50), nullable=True), schema="public")
    op.add_column("agent_events", sa.Column("resolution_note", sa.Text(), nullable=True), schema="public")
    op.add_column("agent_events", sa.Column("investigation_notes", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"), schema="public")
    op.add_column("agent_events", sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True), schema="public")
    op.add_column("agent_events", sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False), schema="public")
    op.create_index("ix_agent_events_status", "agent_events", ["status"], unique=False, schema="public")
    op.alter_column("agent_events", "status", server_default=None, schema="public")
    op.alter_column("agent_events", "investigation_notes", server_default=None, schema="public")


def downgrade() -> None:
    op.drop_index("ix_agent_events_status", table_name="agent_events", schema="public")
    op.drop_column("agent_events", "updated_at", schema="public")
    op.drop_column("agent_events", "resolved_at", schema="public")
    op.drop_column("agent_events", "investigation_notes", schema="public")
    op.drop_column("agent_events", "resolution_note", schema="public")
    op.drop_column("agent_events", "resolution", schema="public")
    op.drop_column("agent_events", "assignee_id", schema="public")
    op.drop_column("agent_events", "status", schema="public")
