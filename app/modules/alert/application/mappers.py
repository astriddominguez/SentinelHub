import math

from automapper import mapper

from app.modules.alert.domain.entities import Alert, AlertList
from app.modules.alert.infrastructure.models import AlertModel
from app.modules.alert.presentation.schemas import (
    AlertFilterParams,
    GetAllResponse,
    GetResponse,
)
from app.modules.shared.domain.entities import Pagination
from app.modules.shared.domain.enums import SortOrder
from app.modules.shared.presentation.schemas import PaginationMeta


# ENTITY / MODELS
def model_entity_mapper(model: AlertModel) -> Alert:
    alert: Alert = mapper.to(Alert).map(
        model,
        fields_mapping={
            "id": model.id,
            "rule": model.rule,
            "severity": model.severity,
            "status": model.status,
            "subject": model.subject,
            "event_ids": model.event_ids,
            "assigned_to": model.assigned_to,
            "incident_id": model.incident_id,
            "created_at": model.created_at,
            "updated_at": model.updated_at,
        },
    )
    # BaseEntity declares is_active with init=False, so the mapper can't pass it
    # when creating the entity: it is set afterwards.
    alert.is_active = model.is_active
    return alert


def entity_model_mapper(alert: Alert) -> AlertModel:
    model: AlertModel = mapper.to(AlertModel).map(
        alert,
        fields_mapping={
            "id": alert.id,
            "rule": alert.rule,
            "severity": alert.severity,
            "status": alert.status,
            "subject": alert.subject,
            "event_ids": alert.event_ids,
            "assigned_to": alert.assigned_to,
            "incident_id": alert.incident_id,
            "is_active": alert.is_active,
            "created_at": alert.created_at,
            "updated_at": alert.updated_at,
        },
    )
    return model


# ENTITY / DTOS
def entity_get_mapper(alert: Alert) -> GetResponse:
    return GetResponse(
        id=alert.id,
        rule=alert.rule,
        severity=alert.severity,
        status=alert.status,
        subject=alert.subject,
        event_ids=alert.event_ids,
        assigned_to=alert.assigned_to,
        incident_id=alert.incident_id,
        created_at=alert.created_at,
        updated_at=alert.updated_at,
    )


def get_all_entity_mapper(query_params: AlertFilterParams) -> Pagination:
    # Filters (status, severity, assigned_to, dates) are passed to the use case
    # separately.
    return Pagination(
        page=query_params.page,
        per_page=query_params.limit,
        sort_order=SortOrder(query_params.sort_order),
    )


def entities_get_all_mapper(
    alert_list: AlertList, pagination: Pagination
) -> GetAllResponse:
    total = alert_list.total
    total_pages = math.ceil(total / pagination.per_page) if pagination.per_page else 0

    return GetAllResponse(
        alerts=[entity_get_mapper(alert) for alert in alert_list.items],
        pagination=PaginationMeta(
            total=total,
            page=pagination.page,
            limit=pagination.per_page,
            total_pages=total_pages,
            has_next=pagination.page < total_pages,
            has_prev=pagination.page > 1,
        ),
    )
