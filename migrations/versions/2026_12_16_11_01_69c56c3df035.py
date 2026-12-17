"""
Revision Message: alert event_ids as uuid

Revision ID: 69c56c3df035
Revises: 3c1d7e9a2f54
Create Date: 2026-12-16 11:01:34.794363

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "69c56c3df035"
down_revision: str | Sequence[str] | None = "3c1d7e9a2f54"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # PostgreSQL can't cast varchar[] to uuid[] on its own (needs USING), and the
    # current default '{}'::varchar[] blocks the change: drop it, change the type,
    # and set it again.
    op.alter_column("sentinelhub_alerts", "event_ids", server_default=None)
    op.alter_column(
        "sentinelhub_alerts",
        "event_ids",
        existing_type=postgresql.ARRAY(sa.VARCHAR(length=24)),
        type_=postgresql.ARRAY(sa.UUID()),
        postgresql_using="event_ids::uuid[]",
        comment="References to the MongoDB events (UUID) that triggered the alert",
        existing_comment="References to the MongoDB events (ObjectIds) that triggered the alert",
        existing_nullable=False,
    )
    op.alter_column("sentinelhub_alerts", "event_ids", server_default=sa.text("'{}'"))


def downgrade() -> None:
    # A UUID (36 characters) doesn't fit in the old varchar(24): casting would
    # silently cut every id. The references are emptied instead.
    op.alter_column("sentinelhub_alerts", "event_ids", server_default=None)
    op.alter_column(
        "sentinelhub_alerts",
        "event_ids",
        existing_type=postgresql.ARRAY(sa.UUID()),
        type_=postgresql.ARRAY(sa.VARCHAR(length=24)),
        postgresql_using="'{}'::varchar(24)[]",
        comment="References to the MongoDB events (ObjectIds) that triggered the alert",
        existing_comment="References to the MongoDB events (UUID) that triggered the alert",
        existing_nullable=False,
    )
    op.alter_column("sentinelhub_alerts", "event_ids", server_default=sa.text("'{}'"))
