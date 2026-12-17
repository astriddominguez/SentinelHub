from uuid import UUID

from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.alert.application.exceptions import AlertException
from app.modules.alert.application.interfaces import IAlertRepository
from app.modules.alert.application.mappers import (
    entity_model_mapper,
    model_entity_mapper,
)
from app.modules.alert.domain.entities import Alert
from app.modules.alert.domain.enums import AlertStatus
from app.modules.alert.infrastructure.models import AlertModel
from app.modules.shared.application.exceptions import StandardException

# Statuses in which an alert is still being handled: a new detection for the
# same rule and subject must not create another alert.
OPEN_STATUSES = (AlertStatus.NEW, AlertStatus.IN_REVIEW)


class PostgresAlertRepository(IAlertRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # CREATE
    async def create(self, alert: Alert) -> Alert:
        try:
            logger.info(f"Creating alert for rule {alert.rule} in database.")

            db_alert: AlertModel = entity_model_mapper(alert)

            self.session.add(db_alert)
            await self.session.flush()

            logger.info(
                f"Alert for rule {alert.rule} with id {db_alert.id} created successfully."
            )
            return model_entity_mapper(db_alert)
        except StandardException:
            raise
        except Exception as e:
            logger.opt(exception=e).error(
                "An error occurred in the create alert repository."
            )
            raise AlertException()

    # READ
    async def get_by_id(self, alert_id: UUID) -> Alert | None:
        try:
            logger.info(f"Retrieving alert with id {alert_id} from database.")

            statement = select(AlertModel).where(
                AlertModel.id == alert_id,
                AlertModel.is_active.is_(True),
            )

            result = await self.session.execute(statement)
            alert_model: AlertModel | None = result.scalar_one_or_none()

            # Not found is not an error here: the use case decides (404, etc.)
            if alert_model is None:
                logger.info(f"Alert with id {alert_id} not found in database.")
                return None

            logger.info(f"Alert with id {alert_id} retrieved successfully.")
            return model_entity_mapper(alert_model)
        except StandardException:
            raise
        except Exception as e:
            logger.opt(exception=e).error(
                "An error occurred in the get alert by id repository."
            )
            raise AlertException()

    async def get_open_by_rule_and_subject(
        self, rule: str, subject: str
    ) -> Alert | None:
        try:
            logger.info(f"Retrieving open alert for rule {rule} from database.")

            # Two events processed at the same time could create two open alerts
            # before either sees the other: take the most recent one instead of
            # failing with scalar_one_or_none().
            statement = (
                select(AlertModel)
                .where(
                    AlertModel.rule == rule,
                    AlertModel.subject == subject,
                    AlertModel.status.in_(OPEN_STATUSES),
                    AlertModel.is_active.is_(True),
                )
                .order_by(AlertModel.created_at.desc())
                .limit(1)
            )

            result = await self.session.execute(statement)
            alert_model: AlertModel | None = result.scalars().first()

            if alert_model is None:
                logger.info(f"No open alert found for rule {rule}.")
                return None

            logger.info(f"Open alert {alert_model.id} found for rule {rule}.")
            return model_entity_mapper(alert_model)
        except StandardException:
            raise
        except Exception as e:
            logger.opt(exception=e).error(
                "An error occurred in the get open alert by rule and subject repository."
            )
            raise AlertException()
