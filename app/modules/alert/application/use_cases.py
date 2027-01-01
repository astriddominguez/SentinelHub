from datetime import datetime
from uuid import UUID

from loguru import logger

from app.modules.alert.application.exceptions import (
    AlertAssigneeNotFoundException,
    AlertException,
    AlertIdNotFoundException,
    AlertInvalidAssigneeRoleException,
    AlertInvalidDateRangeException,
    AlertStateConflictException,
)
from app.modules.alert.application.interfaces import IAlertRepository
from app.modules.alert.domain.entities import (
    Alert,
    AlertList,
    InvalidAlertAssignment,
    InvalidAlertStatusTransition,
)
from app.modules.alert.domain.enums import AlertSeverity, AlertStatus
from app.modules.audit.application.interfaces import IAuditRepository
from app.modules.audit.domain.entities import AuditLog
from app.modules.audit.domain.enums import AuditAction, AuditEntity
from app.modules.shared.application.exceptions import (
    DomainException,
    StandardException,
)
from app.modules.shared.application.interfaces import IUnitOfWork
from app.modules.shared.domain.entities import DomainError, Pagination
from app.modules.shared.domain.enums import Role
from app.modules.user.application.interfaces import IUserRepository
from app.modules.user.domain.entities import User


class AlertUseCases:
    def __init__(self, repository: IAlertRepository) -> None:
        self.repository = repository

    # CREATE (commented out, not deleted): not used, alerts are only created by
    # EvaluateEvent in the detection module. Kept in case an endpoint needs it.
    # async def create(self, alert: Alert) -> Alert:
    #     try:
    #         logger.debug(f"Initializing create alert use case for alert {alert.id}.")
    #
    #         alert = await self.repository.create(alert)
    #
    #         logger.debug(
    #             f"Create alert use case completed successfully for alert {alert.id}."
    #         )
    #         return alert
    #     except StandardException:
    #         raise
    #     except DomainError as e:
    #         raise DomainException(e)
    #     except Exception as e:
    #         logger.opt(exception=e).error(
    #             "An unexpected error occurred during the create alert use case."
    #         )
    #         raise AlertException()

    # READ
    async def get_by_id(self, alert_id: UUID) -> Alert:
        try:
            logger.debug(f"Initializing get alert by id use case for alert {alert_id}.")

            alert = await self.repository.get_by_id(alert_id)
            if alert is None:
                logger.info(f"Alert with id '{alert_id}' not found. Raising exception.")
                raise AlertIdNotFoundException(alert_id=str(alert_id))

            logger.debug(
                f"Get alert by id use case completed successfully for alert {alert_id}."
            )
            return alert
        except StandardException:
            raise
        except DomainError as e:
            raise DomainException(e)
        except Exception as e:
            logger.opt(exception=e).error(
                "An unexpected error occurred during the get alert by id use case."
            )
            raise AlertException()

    async def get_all(
        self,
        pagination: Pagination,
        status: AlertStatus | None = None,
        severity: AlertSeverity | None = None,
        assigned_to: UUID | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> AlertList:
        try:
            logger.debug("Initializing get all alerts use case.")

            if start_date and end_date and start_date > end_date:
                logger.info(
                    "Start date is later than end date. Raising invalid date range exception."
                )
                raise AlertInvalidDateRangeException()

            alert_list = await self.repository.get_filtered(
                pagination=pagination,
                status=status,
                severity=severity,
                assigned_to=assigned_to,
                start_date=start_date,
                end_date=end_date,
            )

            logger.debug(
                f"Get all alerts use case completed. Found {len(alert_list.items)} of {alert_list.total} total."
            )
            return alert_list
        except StandardException:
            raise
        except DomainError as e:
            raise DomainException(e)
        except Exception as e:
            logger.opt(exception=e).error(
                "An unexpected error occurred during the get all alerts use case."
            )
            raise AlertException()


class UpdateAlert:
    """
    Updates an alert's status and/or assigned analyst.

    Ensures that every change is recorded in the audit log and that all
    modifications are persisted atomically within a single transaction.
    """

    def __init__(
        self,
        alert_repository: IAlertRepository,
        audit_repository: IAuditRepository,
        user_repository: IUserRepository,
        unit_of_work: IUnitOfWork,
    ) -> None:
        self.alert_repository = alert_repository
        self.audit_repository = audit_repository
        self.user_repository = user_repository
        self.unit_of_work = unit_of_work

    async def update(
        self,
        alert_id: UUID,
        performed_by: UUID,
        status: AlertStatus | None = None,
        assigned_to: UUID | None = None,
    ) -> Alert:
        try:
            logger.debug(
                f"Initializing update alert use case for alert {alert_id}, "
                f"performed by {performed_by}."
            )

            alert = await self.alert_repository.get_by_id(alert_id=alert_id)

            if alert is None:
                raise AlertIdNotFoundException(alert_id=str(alert_id))

            # The audit log entries are collected while the alert is changed, and
            # only saved at the end: if any change is not allowed, nothing is.
            audit_logs: list[AuditLog] = []

            # Whether the user exists and has a valid role needs the database,
            # so it is checked here and not in Alert.assign.
            if assigned_to is not None:
                assignee = await self.user_repository.get_by_id(User(id=assigned_to))
                if assignee is None:
                    raise AlertAssigneeNotFoundException(assignee_id=str(assigned_to))
                if assignee.role not in [Role.ANALYST, Role.ADMIN]:
                    raise AlertInvalidAssigneeRoleException(
                        assignee_id=str(assigned_to)
                    )

                old_assigned_to = alert.assigned_to
                alert.assign(assigned_to)

                audit_logs.append(
                    AuditLog(
                        user_id=performed_by,
                        action=AuditAction.ALERT_ASSIGNED,
                        entity=AuditEntity.ALERT,
                        entity_id=str(alert_id),
                        old_value={
                            "assigned_to": str(old_assigned_to)
                            if old_assigned_to
                            else None
                        },
                        new_value={"assigned_to": str(assigned_to)},
                    )
                )

            if status is not None:
                old_status = alert.status
                alert.change_status(status)

                audit_logs.append(
                    AuditLog(
                        user_id=performed_by,
                        action=AuditAction.ALERT_STATUS_CHANGED,
                        entity=AuditEntity.ALERT,
                        entity_id=str(alert_id),
                        old_value={"status": old_status.value},
                        new_value={"status": status.value},
                    )
                )

            # Everything was checked: now it is written. Nothing is saved for
            # good until the commit, so if any of these steps fails, none is.
            updated = await self.alert_repository.update(alert)
            for audit_log in audit_logs:
                await self.audit_repository.create(audit_log=audit_log)
            await self.unit_of_work.commit()

            logger.debug(f"Update alert use case completed for alert {alert_id}.")
            return updated

        except StandardException:
            await self.unit_of_work.rollback()
            raise
        except (InvalidAlertStatusTransition, InvalidAlertAssignment) as e:
            await self.unit_of_work.rollback()
            raise AlertStateConflictException(e)
        except DomainError as e:
            await self.unit_of_work.rollback()
            raise DomainException(e)
        except Exception as e:
            await self.unit_of_work.rollback()
            logger.opt(exception=e).error(
                "An unexpected error occurred during the update alert use case."
            )
            raise AlertException()
