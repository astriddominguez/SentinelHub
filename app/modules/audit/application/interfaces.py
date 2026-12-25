from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.modules.audit.domain.entities import AuditLog, AuditLogList
from app.modules.audit.domain.enums import AuditAction, AuditEntity
from app.modules.shared.domain.entities import Pagination


class IAuditRepository(Protocol):
    """
    Contract for audit log persistence and retrieval.

    It only has insert and read operations, on purpose: an audit log entry is
    never modified or deleted, so there is no update or delete to call.
    """

    # CREATE
    async def create(self, audit_log: AuditLog) -> AuditLog:
        """
        Create an audit log entry. The returned entry has its id and
        created_at set.

        It doesn't commit: the entry must be saved in the same transaction as
        the change it records, and the use case decides when to commit.
        """
        ...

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
        """
        Retrieve a page of audit log entries matching the provided filters. A
        filter left as None is not applied. Dates filter on created_at.
        """
        ...
