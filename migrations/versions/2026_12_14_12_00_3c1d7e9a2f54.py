"""
Revision Message: remove knowledge notification types

Revision ID: 3c1d7e9a2f54
Revises: b0f88a8c4145
Create Date: 2026-12-14 12:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

revision: str = "3c1d7e9a2f54"
down_revision: str | Sequence[str] | None = "b0f88a8c4145"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# The KNOWLEDGE_* values came from the original template, whose knowledge module
# does not exist in SentinelHub. PostgreSQL cannot drop values from an enum type,
# so the type is recreated with the values that are still valid.
TABLE = "sentinelhub_notifications"
COLUMN = "notification_type"
ENUM = "notification_type_enum"
KNOWLEDGE_VALUES = ("KNOWLEDGE_CREATED", "KNOWLEDGE_UPDATED", "KNOWLEDGE_DELETED")
CURRENT_VALUES = ("SYSTEM_ALERT",)


def _recreate_enum(values: tuple[str, ...]) -> None:
    labels = ", ".join(f"'{value}'" for value in values)
    op.execute(f"ALTER TYPE {ENUM} RENAME TO {ENUM}_old")
    op.execute(f"CREATE TYPE {ENUM} AS ENUM ({labels})")
    op.execute(
        f"ALTER TABLE {TABLE} ALTER COLUMN {COLUMN} "
        f"TYPE {ENUM} USING {COLUMN}::text::{ENUM}"
    )
    op.execute(f"DROP TYPE {ENUM}_old")


def upgrade() -> None:
    # No code creates knowledge notifications, but remove any leftover rows so
    # the cast to the new type cannot fail.
    knowledge = ", ".join(f"'{value}'" for value in KNOWLEDGE_VALUES)
    op.execute(f"DELETE FROM {TABLE} WHERE {COLUMN}::text IN ({knowledge})")
    _recreate_enum(CURRENT_VALUES)


def downgrade() -> None:
    _recreate_enum(KNOWLEDGE_VALUES + CURRENT_VALUES)
