from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from loguru import logger

from app.core.security import authenticate_user
from app.modules.alert.application.exceptions import AlertException
from app.modules.alert.application.mappers import (
    entities_get_all_mapper,
    entity_get_mapper,
    get_all_entity_mapper,
)
from app.modules.alert.application.use_cases import AlertUseCases
from app.modules.alert.presentation.dependencies import get_alert_use_cases
from app.modules.alert.presentation.docs import (
    get_all_docs,
    get_docs,
    router_docs,
)
from app.modules.alert.presentation.schemas import (
    AlertFilterParams,
    GetAllResponse,
    GetResponse,
)
from app.modules.authentication.domain.entities import Authentication
from app.modules.shared.application.exceptions import (
    DomainException,
    StandardException,
)
from app.modules.shared.domain.entities import DomainError

router = APIRouter(**router_docs)


# READ
@router.get("/", **get_all_docs)
@router.get("", include_in_schema=False)
async def get_all(
    authentication: Annotated[Authentication, Depends(authenticate_user)],
    use_case: Annotated[AlertUseCases, Depends(get_alert_use_cases)],
    query_params: Annotated[AlertFilterParams, Depends()],
) -> GetAllResponse:
    try:
        pagination = get_all_entity_mapper(query_params)
        alert_list = await use_case.get_all(
            pagination=pagination,
            status=query_params.status,
            severity=query_params.severity,
            assigned_to=query_params.assigned_to,
            start_date=query_params.start_date,
            end_date=query_params.end_date,
        )
        output = entities_get_all_mapper(alert_list, pagination)

        return output
    except StandardException:
        raise
    except DomainError as e:
        raise DomainException(e)
    except Exception as e:
        logger.opt(exception=e).error(
            "An error occurred in the get all alerts endpoint."
        )
        raise AlertException()


@router.get("/{id}/", **get_docs)
@router.get("/{id}", include_in_schema=False)
async def get_by_id(
    id: UUID,
    authentication: Annotated[Authentication, Depends(authenticate_user)],
    use_case: Annotated[AlertUseCases, Depends(get_alert_use_cases)],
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
            "An error occurred in the get alert by id endpoint."
        )
        raise AlertException()
