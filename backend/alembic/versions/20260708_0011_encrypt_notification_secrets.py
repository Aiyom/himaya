"""encrypt existing notification credentials with the dedicated data key

Revision ID: 20260708_0011
Revises: 20260707_0010
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.core.secret_store import encrypt_secret

revision: str = "20260708_0011"
down_revision: str | None = "20260707_0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    connection = op.get_bind()
    rows = connection.execute(
        sa.text(
            "SELECT id, smtp_password, slack_webhook_url "
            "FROM public.notification_channels"
        )
    ).mappings()
    for row in rows:
        connection.execute(
            sa.text(
                "UPDATE public.notification_channels "
                "SET smtp_password = :smtp_password, slack_webhook_url = :webhook "
                "WHERE id = :id"
            ),
            {
                "id": row["id"],
                "smtp_password": encrypt_secret(row["smtp_password"]),
                "webhook": encrypt_secret(row["slack_webhook_url"]),
            },
        )


def downgrade() -> None:
    # Encryption is intentionally irreversible at the migration layer.
    pass
