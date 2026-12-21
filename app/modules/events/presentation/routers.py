from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends
from loguru import logger

from app.core.security import authenticate_analyst
from app.modules.authentication.domain.entities import Authentication
from app.modules.detection.presentation.dependencies import evaluate_event_in_background
from app.modules.events.application.exceptions import EventException
from app.modules.events.application.mappers import (
    create_entity_mapper,
    entities_get_all_mapper,
    entity_create_mapper,
    entity_get_mapper,
    get_all_entity_mapper,
)
from app.modules.events.application.use_cases import EventUseCases
from app.modules.events.presentation.dependencies import get_event_use_cases
from app.modules.events.presentation.docs import (
    create_docs,
    get_all_docs,
    get_docs,
    router_docs,
)
from app.modules.events.presentation.schemas import (
    CreateEventResponse,
    CreateRequest,
    EventFilterParams,
    GetAllResponse,
    GetResponse,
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
    payload: CreateRequest,
    authentication: Annotated[Authentication, Depends(authenticate_analyst)],
    use_case: Annotated[EventUseCases, Depends(get_event_use_cases)],
    background_tasks: BackgroundTasks,
) -> CreateEventResponse:
    try:
        request_domain = create_entity_mapper(payload)
        response_domain = await use_case.create(request_domain)
        background_tasks.add_task(evaluate_event_in_background, response_domain)
        output = entity_create_mapper(response_domain)

        return output
    except StandardException:
        raise
    except DomainError as e:
        raise DomainException(e)
    except Exception as e:
        logger.opt(exception=e).error("An error occurred in the create event endpoint.")
        raise EventException()


# READ
@router.get("/", **get_all_docs)
@router.get("", include_in_schema=False)
async def get_all(
    authentication: Annotated[Authentication, Depends(authenticate_analyst)],
    use_case: Annotated[EventUseCases, Depends(get_event_use_cases)],
    query_params: Annotated[EventFilterParams, Depends()],
) -> GetAllResponse:
    try:
        pagination = get_all_entity_mapper(query_params)
        event_list = await use_case.get_all(
            pagination=pagination,
            event_type=query_params.event_type,
            user=query_params.user,
            start_date=query_params.start_date,
            end_date=query_params.end_date,
        )
        output = entities_get_all_mapper(event_list, pagination)

        return output
    except StandardException:
        raise
    except DomainError as e:
        raise DomainException(e)
    except Exception as e:
        logger.opt(exception=e).error(
            "An error occurred in the get all events endpoint."
        )
        raise EventException()


@router.get("/{id}/", **get_docs)
@router.get("/{id}", include_in_schema=False)
async def get_by_id(
    id: UUID,
    authentication: Annotated[Authentication, Depends(authenticate_analyst)],
    use_case: Annotated[EventUseCases, Depends(get_event_use_cases)],
) -> GetResponse:
    try:
        response_domain = await use_case.get_by_id(id)
        output = entity_get_mapper(response_domain)

        return output
    except StandardException:
        raise
    except DomainError as e:
        raise DomainException(e)
    except Exception as e:
        logger.opt(exception=e).error(
            "An error occurred in the get event by id endpoint."
        )
        raise EventException()
