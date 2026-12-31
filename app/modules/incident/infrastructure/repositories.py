from uuid import UUID

from loguru import logger
from sqlalchemy import ColumnElement, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.incident.application.exceptions import IncidentException
from app.modules.incident.application.interfaces import IIncidentRepository
from app.modules.incident.application.mappers import (
    entity_model_mapper,
    model_entity_mapper,
)
from app.modules.incident.domain.entities import Incident, IncidentList
from app.modules.incident.domain.enums import IncidentStatus
from app.modules.incident.infrastructure.models import IncidentModel
from app.modules.shared.application.exceptions import StandardException
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import SortOrder


class PostgresIncidentRepository(IIncidentRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # CREATE
    async def create(self, incident: Incident) -> Incident:
        try:
            logger.info("Creating incident in database.")

            db_incident: IncidentModel = entity_model_mapper(incident)

            self.session.add(db_incident)
            await self.session.flush()

            logger.info(f"Incident with id {db_incident.id} created successfully.")
            return model_entity_mapper(db_incident)
        except StandardException:
            raise
        except Exception as e:
            logger.opt(exception=e).error(
                "An error occurred in the create incident repository."
            )
            raise IncidentException()

    # READ
    async def get_by_id(self, incident_id: UUID) -> Incident | None:
        try:
            logger.info(f"Retrieving incident with id {incident_id} from database.")

            statement = select(IncidentModel).where(
                IncidentModel.id == incident_id,
                IncidentModel.is_active.is_(True),
            )

            result = await self.session.execute(statement)
            incident_model: IncidentModel | None = result.scalar_one_or_none()

            # Not found is not an error here: the use case decides (404, etc.)
            if incident_model is None:
                logger.info(f"Incident with id {incident_id} not found in database.")
                return None

            logger.info(f"Incident with id {incident_id} retrieved successfully.")
            return model_entity_mapper(incident_model)
        except StandardException:
            raise
        except Exception as e:
            logger.opt(exception=e).error(
                "An error occurred in the get incident by id repository."
            )
            raise IncidentException()

    async def get_filtered(
        self, pagination: Pagination, status: IncidentStatus | None = None
    ) -> IncidentList:
        try:
            logger.info("Getting filtered incidents from database.")

            conditions: list[ColumnElement[bool]] = [IncidentModel.is_active.is_(True)]
            if status is not None:
                conditions.append(IncidentModel.status == status)

            ordering = (
                IncidentModel.created_at.asc()
                if pagination.sort_order == SortOrder.ASC
                else IncidentModel.created_at.desc()
            )
            statement = (
                select(IncidentModel)
                .where(*conditions)
                .order_by(ordering)
                .offset(pagination.offset)
                .limit(pagination.per_page)
            )
            # Separate count query: a page past the end still gets the total.
            count_statement = (
                select(func.count()).select_from(IncidentModel).where(*conditions)
            )

            result = await self.session.execute(statement)
            models = result.scalars().all()
            total = await self.session.scalar(count_statement) or 0

            incident_list = IncidentList(
                items=[model_entity_mapper(model) for model in models],
                total=total,
            )

            logger.info(
                f"Retrieved {len(incident_list.items)} of {incident_list.total} incident(s) from database."
            )
            return incident_list
        except StandardException:
            raise
        except Exception as e:
            logger.opt(exception=e).error(
                "An error occurred in the get filtered incidents repository."
            )
            raise IncidentException()
