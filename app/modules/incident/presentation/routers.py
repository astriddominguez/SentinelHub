from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from loguru import logger

from app.core.security import authenticate_user
from app.modules.authentication.domain.entities import Authentication
from app.modules.incident.application.exceptions import IncidentException
from app.modules.incident.application.mappers import (
    entities_get_all_mapper,
    entity_get_mapper,
    get_all_entity_mapper,
)
from app.modules.incident.application.use_cases import (
    CreateIncident,
    IncidentUseCases,
)
from app.modules.incident.presentation.dependencies import (
    get_create_incident,
    get_incident_use_cases,
)
from app.modules.incident.presentation.docs import (
    create_docs,
    get_all_docs,
    get_docs,
    router_docs,
)
from app.modules.incident.presentation.schemas import (
    CreateRequest,
    GetAllResponse,
    GetResponse,
    IncidentFilterParams,
)
from app.modules.shared.application.exceptions import (
    DomainException,
    StandardException,
)
from app.modules.shared.domain.entities import DomainError

router = APIRouter(**router_docs)


# CREATE
@router.post("/", **create_docs)
@router.post("", include_in_schema=False, status_code=create_docs["status_code"])
async def create(
    request: CreateRequest,
    authentication: Annotated[Authentication, Depends(authenticate_user)],
    use_case: Annotated[CreateIncident, Depends(get_create_incident)],
) -> GetResponse:
    try:
        response_domain = await use_case.create(
            title=request.title,
            description=request.description,
            alert_ids=request.alert_ids,
            performed_by=authentication.user.id,
        )
        return entity_get_mapper(response_domain)
    except StandardException:
        raise
    except DomainError as e:
        raise DomainException(e)
    except Exception as e:
        logger.opt(exception=e).error(
            "An error occurred in the create incident endpoint."
        )
        raise IncidentException()


# READ
@router.get("/", **get_all_docs)
@router.get("", include_in_schema=False)
async def get_all(
    authentication: Annotated[Authentication, Depends(authenticate_user)],
    use_case: Annotated[IncidentUseCases, Depends(get_incident_use_cases)],
    query_params: Annotated[IncidentFilterParams, Depends()],
) -> GetAllResponse:
    try:
        pagination = get_all_entity_mapper(query_params)
        incident_list = await use_case.get_all(
            pagination=pagination, status=query_params.status
        )
        return entities_get_all_mapper(incident_list, pagination)
    except StandardException:
        raise
    except DomainError as e:
        raise DomainException(e)
    except Exception as e:
        logger.opt(exception=e).error(
            "An error occurred in the get all incidents endpoint."
        )
        raise IncidentException()


@router.get("/{id}/", **get_docs)
@router.get("/{id}", include_in_schema=False)
async def get_by_id(
    id: UUID,
    authentication: Annotated[Authentication, Depends(authenticate_user)],
    use_case: Annotated[IncidentUseCases, Depends(get_incident_use_cases)],
) -> GetResponse:
    try:
        response_domain = await use_case.get_by_id(id)
        return entity_get_mapper(response_domain)
    except StandardException:
        raise
    except DomainError as e:
        raise DomainException(e)
    except Exception as e:
        logger.opt(exception=e).error(
            "An error occurred in the get incident by id endpoint."
        )
        raise IncidentException()
