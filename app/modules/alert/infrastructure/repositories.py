from datetime import datetime
from uuid import UUID

from loguru import logger
from sqlalchemy import ColumnElement, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.alert.application.exceptions import (
    AlertException,
    AlertIdNotFoundException,
)
from app.modules.alert.application.interfaces import IAlertRepository
from app.modules.alert.application.mappers import (
    entity_model_mapper,
    model_entity_mapper,
)
from app.modules.alert.domain.entities import Alert, AlertList
from app.modules.alert.domain.enums import (
    OPEN_ALERT_STATUSES,
    AlertSeverity,
    AlertStatus,
)
from app.modules.alert.infrastructure.models import AlertModel
from app.modules.shared.application.exceptions import StandardException
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import SortOrder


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
                    AlertModel.status.in_(OPEN_ALERT_STATUSES),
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

    async def get_filtered(
        self,
        pagination: Pagination,
        status: AlertStatus | None = None,
        severity: AlertSeverity | None = None,
        assigned_to: UUID | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> AlertList:
        try:
            logger.info("Getting filtered alerts from database.")

            # Only the filters that were provided become part of the query.
            conditions: list[ColumnElement[bool]] = [AlertModel.is_active.is_(True)]
            if status is not None:
                conditions.append(AlertModel.status == status)
            if severity is not None:
                conditions.append(AlertModel.severity == severity)
            if assigned_to is not None:
                conditions.append(AlertModel.assigned_to == assigned_to)
            if start_date is not None:
                conditions.append(AlertModel.created_at >= start_date)
            if end_date is not None:
                conditions.append(AlertModel.created_at <= end_date)

            ordering = (
                AlertModel.created_at.asc()
                if pagination.sort_order == SortOrder.ASC
                else AlertModel.created_at.desc()
            )
            statement = (
                select(AlertModel)
                .where(*conditions)
                .order_by(ordering)
                .offset(pagination.offset)
                .limit(pagination.per_page)
            )
            # The total is counted on its own query, not with a window function
            # on the page: a page past the end has no rows to carry the total.
            count_statement = (
                select(func.count()).select_from(AlertModel).where(*conditions)
            )

            result = await self.session.execute(statement)
            models = result.scalars().all()
            total = await self.session.scalar(count_statement) or 0

            alert_list = AlertList(
                items=[model_entity_mapper(model) for model in models],
                total=total,
            )

            logger.info(
                f"Retrieved {len(alert_list.items)} of {alert_list.total} alert(s) from database."
            )
            return alert_list
        except StandardException:
            raise
        except Exception as e:
            logger.opt(exception=e).error(
                "An error occurred in the get filtered alerts repository."
            )
            raise AlertException()

    # UPDATE
    async def update(self, alert: Alert) -> Alert:
        try:
            logger.info(f"Updating alert with id {alert.id} in database.")

            statement = select(AlertModel).where(
                AlertModel.id == alert.id,
                AlertModel.is_active.is_(True),
            )
            result = await self.session.execute(statement)
            alert_model: AlertModel | None = result.scalar_one_or_none()

            # The use case loaded the alert before changing it, so this should
            # not happen: if it does, saying nothing would audit a change that
            # was never saved.
            if alert_model is None:
                logger.info(f"Alert with id {alert.id} not found in database.")
                raise AlertIdNotFoundException(alert_id=str(alert.id))

            # Only the fields that can change: the entity methods (change_status,
            # assign, attach_to_incident) have already checked the rules.
            alert_model.status = alert.status
            alert_model.assigned_to = alert.assigned_to
            alert_model.incident_id = alert.incident_id

            # flush sends the UPDATE now, so database errors (e.g. the foreign
            # key of assigned_to) are raised here; the use case commits.
            # updated_at is set by PostgreSQL (onupdate=func.now()) and comes
            # back in the same UPDATE, because Base uses eager_defaults=True.
            await self.session.flush()

            logger.info(f"Alert with id {alert.id} updated successfully.")
            return model_entity_mapper(alert_model)
        except StandardException:
            raise
        except Exception as e:
            logger.opt(exception=e).error(
                "An error occurred in the update alert repository."
            )
            raise AlertException()
