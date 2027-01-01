from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.modules.audit.application.interfaces import IAuditRepository
from app.modules.audit.domain.entities import AuditLog, AuditLogList
from app.modules.audit.domain.enums import AuditAction, AuditEntity
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import SortOrder


def _created_at(audit_log: AuditLog) -> datetime:
    # create() always fills created_at: this only tells mypy it isn't None
    assert audit_log.created_at is not None
    return audit_log.created_at


class InMemoryAuditRepository(IAuditRepository):
    """
    IAuditRepository kept in a list, for tests that don't need PostgreSQL.
    A list, not a dict: entries are only added, and it keeps their order.
    """

    def __init__(self) -> None:
        self.audit_logs: list[AuditLog] = []

    # CREATE
    async def create(self, audit_log: AuditLog) -> AuditLog:
        # PostgreSQL fills id and created_at: do the same, on a copy.
        # created_at must have a time zone, or AuditLog rejects it.
        created = replace(audit_log, id=uuid4(), created_at=datetime.now(UTC))
        self.audit_logs.append(created)
        return created

    # READ
    async def get_filtered(
        self,
        pagination: Pagination,
        user_id: UUID | None = None,
        action: AuditAction | None = None,
        entity: AuditEntity | None = None,
        entity_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> AuditLogList:

        matches = [
            audit
            for audit in self.audit_logs
            # No is_active filter: audit log entries are never deleted
            if (user_id is None or audit.user_id == user_id)
            and (action is None or audit.action == action)
            and (entity is None or audit.entity == entity)
            and (entity_id is None or audit.entity_id == entity_id)
            and (start_date is None or _created_at(audit) >= start_date)
            and (end_date is None or _created_at(audit) <= end_date)
        ]

        matches.sort(
            key=_created_at,
            reverse=pagination.sort_order == SortOrder.DESC,
        )

        page = matches[pagination.offset : pagination.offset + pagination.per_page]
        return AuditLogList(items=page, total=len(matches))
