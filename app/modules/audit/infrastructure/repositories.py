from datetime import datetime
from uuid import UUID

from loguru import logger
from sqlalchemy import ColumnElement, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.application.exceptions import AuditException
from app.modules.audit.application.interfaces import IAuditRepository
from app.modules.audit.application.mappers import (
    entity_model_mapper,
    model_entity_mapper,
)
from app.modules.audit.domain.entities import AuditLog, AuditLogList
from app.modules.audit.domain.enums import AuditAction, AuditEntity
from app.modules.audit.infrastructure.models import AuditLogModel
from app.modules.shared.application.exceptions import StandardException
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import SortOrder


class PostgresAuditRepository(IAuditRepository):
    """
    Only insert and read: an audit log entry is never modified or deleted.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # CREATE
    async def create(self, audit_log: AuditLog) -> AuditLog:
        try:
            logger.info(
                f"Creating audit log {audit_log.action.value} for "
                f"{audit_log.entity.value} {audit_log.entity_id} in database."
            )

            db_audit_log: AuditLogModel = entity_model_mapper(audit_log)

            # flush, not commit: the entry is saved in the same transaction as
            # the change it records, and the use case commits it.
            self.session.add(db_audit_log)
            await self.session.flush()

            logger.info(f"Audit log with id {db_audit_log.id} created successfully.")
            return model_entity_mapper(db_audit_log)
        except StandardException:
            raise
        except Exception as e:
            logger.opt(exception=e).error(
                "An error occurred in the create audit log repository."
            )
            raise AuditException()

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
        try:
            logger.info("Getting filtered audit logs from database.")

            # Only the filters that were provided become part of the query.
            # There is no is_active filter: audit log entries are never deleted.
            conditions: list[ColumnElement[bool]] = []
            if user_id is not None:
                conditions.append(AuditLogModel.user_id == user_id)
            # action and entity are stored as plain strings: compare the value.
            if action is not None:
                conditions.append(AuditLogModel.action == action.value)
            if entity is not None:
                conditions.append(AuditLogModel.entity == entity.value)
            if entity_id is not None:
                conditions.append(AuditLogModel.entity_id == entity_id)
            if start_date is not None:
                conditions.append(AuditLogModel.created_at >= start_date)
            if end_date is not None:
                conditions.append(AuditLogModel.created_at <= end_date)

            ordering = (
                AuditLogModel.created_at.asc()
                if pagination.sort_order == SortOrder.ASC
                else AuditLogModel.created_at.desc()
            )
            statement = (
                select(AuditLogModel)
                .where(*conditions)
                .order_by(ordering)
                .offset(pagination.offset)
                .limit(pagination.per_page)
            )
            # The total is counted on its own query, not with a window function
            # on the page: a page past the end has no rows to carry the total.
            count_statement = (
                select(func.count()).select_from(AuditLogModel).where(*conditions)
            )

            result = await self.session.execute(statement)
            models = result.scalars().all()
            total = await self.session.scalar(count_statement) or 0

            audit_log_list = AuditLogList(
                items=[model_entity_mapper(model) for model in models],
                total=total,
            )

            logger.info(
                f"Retrieved {len(audit_log_list.items)} of {audit_log_list.total} "
                "audit log(s) from database."
            )
            return audit_log_list
        except StandardException:
            raise
        except Exception as e:
            logger.opt(exception=e).error(
                "An error occurred in the get filtered audit logs repository."
            )
            raise AuditException()
