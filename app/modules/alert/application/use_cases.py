from datetime import datetime
from uuid import UUID

from loguru import logger

from app.modules.alert.application.exceptions import (
    AlertException,
    AlertIdNotFoundException,
    AlertInvalidDateRangeException,
)
from app.modules.alert.application.interfaces import IAlertRepository
from app.modules.alert.domain.entities import Alert, AlertList
from app.modules.alert.domain.enums import AlertSeverity, AlertStatus
from app.modules.shared.application.exceptions import (
    DomainException,
    StandardException,
)
from app.modules.shared.domain.entities import DomainError, Pagination


class AlertUseCases:
    def __init__(self, repository: IAlertRepository) -> None:
        self.repository = repository

    # CREATE
    async def create(self, alert: Alert) -> Alert:
        try:
            logger.debug(f"Initializing create alert use case for alert {alert.id}.")

            alert = await self.repository.create(alert)

            logger.debug(
                f"Create alert use case completed successfully for alert {alert.id}."
            )
            return alert
        except StandardException:
            raise
        except DomainError as e:
            raise DomainException(e)
        except Exception as e:
            logger.opt(exception=e).error(
                "An unexpected error occurred during the create alert use case."
            )
            raise AlertException()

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
