import math

from app.modules.audit.domain.entities import AuditLog, AuditLogList
from app.modules.audit.domain.enums import AuditAction, AuditEntity
from app.modules.audit.infrastructure.models import AuditLogModel
from app.modules.audit.presentation.schemas import (
    AuditLogFilterParams,
    GetAllResponse,
    GetResponse,
)
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import SortOrder
from app.modules.shared.presentation.schemas import PaginationMeta


# ENTITY / MODELS
def model_entity_mapper(model: AuditLogModel) -> AuditLog:
    # The table stores action and entity as plain strings: they are turned
    # back into enums here, because the entity rejects plain strings.
    return AuditLog(
        id=model.id,
        user_id=model.user_id,
        action=AuditAction(model.action),
        entity=AuditEntity(model.entity),
        entity_id=model.entity_id,
        old_value=model.old_value,
        new_value=model.new_value,
        created_at=model.created_at,
    )


def entity_model_mapper(audit_log: AuditLog) -> AuditLogModel:
    model = AuditLogModel(
        user_id=audit_log.user_id,
        action=audit_log.action.value,
        entity=audit_log.entity.value,
        entity_id=audit_log.entity_id,
        old_value=audit_log.old_value,
        new_value=audit_log.new_value,
    )
    # id and created_at are only set when the entity has them: a None would be
    # sent to PostgreSQL as NULL instead of letting it fill the default.
    if audit_log.id is not None:
        model.id = audit_log.id
    if audit_log.created_at is not None:
        model.created_at = audit_log.created_at
    return model


# ENTITY / DTOS
def entity_get_mapper(audit_log: AuditLog) -> GetResponse:
    # id and created_at are only None before PostgreSQL saves the entry: an
    # entry read from the database always has them.
    if audit_log.id is None or audit_log.created_at is None:
        raise ValueError(
            "An audit log entry without id or created_at can't be returned."
        )
    return GetResponse(
        id=audit_log.id,
        created_at=audit_log.created_at,
        user_id=audit_log.user_id,
        action=audit_log.action,
        entity=audit_log.entity,
        entity_id=audit_log.entity_id,
        old_value=audit_log.old_value,
        new_value=audit_log.new_value,
    )


def get_all_entity_mapper(query_params: AuditLogFilterParams) -> Pagination:
    # Filters (user_id, action, entity, entity_id, dates) are passed to the
    # use case separately.
    return Pagination(
        page=query_params.page,
        per_page=query_params.limit,
        sort_order=SortOrder(query_params.sort_order),
    )


def entities_get_all_mapper(
    audit_log_list: AuditLogList, pagination: Pagination
) -> GetAllResponse:
    total = audit_log_list.total
    total_pages = math.ceil(total / pagination.per_page) if pagination.per_page else 0

    return GetAllResponse(
        audit_logs=[entity_get_mapper(audit_log) for audit_log in audit_log_list.items],
        pagination=PaginationMeta(
            total=total,
            page=pagination.page,
            limit=pagination.per_page,
            total_pages=total_pages,
            has_next=pagination.page < total_pages,
            has_prev=pagination.page > 1,
        ),
    )
