from typing import Annotated

from fastapi import APIRouter, Depends
from loguru import logger

from app.core.security import authenticate_user
from app.modules.audit.application.exceptions import AuditException
from app.modules.audit.application.mappers import (
    entities_get_all_mapper,
    get_all_entity_mapper,
)
from app.modules.audit.application.use_cases import AuditUseCases
from app.modules.audit.presentation.dependencies import get_audit_use_cases
from app.modules.audit.presentation.docs import get_all_docs, router_docs
from app.modules.audit.presentation.schemas import (
    AuditLogFilterParams,
    GetAllResponse,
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
    use_case: Annotated[AuditUseCases, Depends(get_audit_use_cases)],
    query_params: Annotated[AuditLogFilterParams, Depends()],
) -> GetAllResponse:
    try:
        pagination = get_all_entity_mapper(query_params)
        audit_log_list = await use_case.get_all(
            pagination=pagination,
            user_id=query_params.user_id,
            action=query_params.action,
            entity=query_params.entity,
            entity_id=query_params.entity_id,
            start_date=query_params.start_date,
            end_date=query_params.end_date,
        )
        return entities_get_all_mapper(audit_log_list, pagination)
    except StandardException:
        raise
    except DomainError as e:
        raise DomainException(e)
    except Exception as e:
        logger.opt(exception=e).error(
            "An error occurred in the get all audit logs endpoint."
        )
        raise AuditException()
