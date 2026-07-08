"""add tenant profile and subscription fields

Revision ID: 20260628_0006
Revises: 20260628_0005
Create Date: 2026-06-28
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260628_0006"
down_revision: str | None = "20260628_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("tenants", sa.Column("industry", sa.String(100), nullable=True), schema="public")
    op.add_column("tenants", sa.Column("city", sa.String(100), nullable=True), schema="public")
    op.add_column("tenants", sa.Column("employee_count", sa.Integer(), nullable=True), schema="public")

    op.add_column("tenants", sa.Column("ceo_name", sa.String(255), nullable=True), schema="public")
    op.add_column("tenants", sa.Column("ceo_email", sa.String(255), nullable=True), schema="public")
    op.add_column("tenants", sa.Column("ceo_phone", sa.String(50), nullable=True), schema="public")

    op.add_column("tenants", sa.Column("it_head_name", sa.String(255), nullable=True), schema="public")
    op.add_column("tenants", sa.Column("it_head_email", sa.String(255), nullable=True), schema="public")
    op.add_column("tenants", sa.Column("it_head_phone", sa.String(50), nullable=True), schema="public")

    op.add_column("tenants", sa.Column("subscription_plan", sa.String(50), server_default="demo", nullable=False), schema="public")
    op.add_column("tenants", sa.Column("subscription_status", sa.String(50), server_default="trial", nullable=False), schema="public")
    op.add_column("tenants", sa.Column("subscription_start", sa.DateTime(timezone=True), nullable=True), schema="public")
    op.add_column("tenants", sa.Column("subscription_end", sa.DateTime(timezone=True), nullable=True), schema="public")

    op.add_column("tenants", sa.Column("notes", sa.Text(), nullable=True), schema="public")


def downgrade() -> None:
    for col in (
        "notes", "subscription_end", "subscription_start", "subscription_status",
        "subscription_plan", "it_head_phone", "it_head_email", "it_head_name",
        "ceo_phone", "ceo_email", "ceo_name", "employee_count", "city", "industry",
    ):
        op.drop_column("tenants", col, schema="public")
