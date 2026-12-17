from automapper import mapper

from app.modules.alert.domain.entities import Alert
from app.modules.alert.infrastructure.models import AlertModel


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
