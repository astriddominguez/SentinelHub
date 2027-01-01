import math

from app.modules.incident.domain.entities import Incident, IncidentList
from app.modules.incident.infrastructure.models import IncidentModel
from app.modules.incident.presentation.schemas import (
    GetAllResponse,
    GetResponse,
    IncidentFilterParams,
)
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import SortOrder
from app.modules.shared.presentation.schemas import PaginationMeta


# ENTITY / MODELS
def model_entity_mapper(model: IncidentModel) -> Incident:
    return Incident(
        id=model.id,
        title=model.title,
        description=model.description,
        status=model.status,
        created_by=model.created_by,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )


def entity_model_mapper(incident: Incident) -> IncidentModel:
    model = IncidentModel(
        title=incident.title,
        description=incident.description,
        status=incident.status,
        created_by=incident.created_by,
    )
    # id and dates are only set when the entity has them: a None would be sent
    # to PostgreSQL as NULL instead of letting it fill the default.
    if incident.id is not None:
        model.id = incident.id
    if incident.created_at is not None:
        model.created_at = incident.created_at
    if incident.updated_at is not None:
        model.updated_at = incident.updated_at
    return model


# ENTITY / DTOS
def entity_get_mapper(incident: Incident) -> GetResponse:
    return GetResponse(
        id=incident.id,
        created_at=incident.created_at,
        updated_at=incident.updated_at,
        title=incident.title,
        description=incident.description,
        status=incident.status,
        created_by=incident.created_by,
    )


def get_all_entity_mapper(query_params: IncidentFilterParams) -> Pagination:
    return Pagination(
        page=query_params.page,
        per_page=query_params.limit,
        sort_order=SortOrder(query_params.sort_order),
    )


def entities_get_all_mapper(
    incident_list: IncidentList, pagination: Pagination
) -> GetAllResponse:
    total = incident_list.total
    total_pages = math.ceil(total / pagination.per_page) if pagination.per_page else 0

    return GetAllResponse(
        incidents=[entity_get_mapper(incident) for incident in incident_list.items],
        pagination=PaginationMeta(
            total=total,
            page=pagination.page,
            limit=pagination.per_page,
            total_pages=total_pages,
            has_next=pagination.page < total_pages,
            has_prev=pagination.page > 1,
        ),
    )
