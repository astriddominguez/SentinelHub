from datetime import datetime
from uuid import UUID

from loguru import logger

from app.modules.audit.application.exceptions import (
    AuditException,
    AuditInvalidDateRangeException,
)
from app.modules.audit.application.interfaces import IAuditRepository
from app.modules.audit.domain.entities import AuditLogList
from app.modules.audit.domain.enums import AuditAction, AuditEntity
from app.modules.shared.application.exceptions import (
    DomainException,
    StandardException,
)
from app.modules.shared.domain.entities import DomainError, Pagination


class AuditUseCases:
    """
    Read-only use cases of the audit log. Entries are written by the use cases
    that change other entities (for example UpdateAlert), never from here.
    """

    def __init__(self, repository: IAuditRepository) -> None:
        self.repository = repository

    async def get_all(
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
            logger.debug("Initializing get all audit logs use case.")

            if start_date and end_date and start_date > end_date:
                logger.info(
                    "Start date is later than end date. Raising invalid date range exception."
                )
                raise AuditInvalidDateRangeException()

            audit_log_list = await self.repository.get_filtered(
                pagination=pagination,
                user_id=user_id,
                action=action,
                entity=entity,
                entity_id=entity_id,
                start_date=start_date,
                end_date=end_date,
            )

            logger.debug(
                f"Get all audit logs use case completed. Found {len(audit_log_list.items)} of {audit_log_list.total} total."
            )
            return audit_log_list
        except StandardException:
            raise
        except DomainError as e:
            raise DomainException(e)
        except Exception as e:
            logger.opt(exception=e).error(
                "An unexpected error occurred during the get all audit logs use case."
            )
            raise AuditException()
