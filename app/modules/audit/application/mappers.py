from app.modules.audit.domain.entities import AuditLog
from app.modules.audit.domain.enums import AuditAction, AuditEntity
from app.modules.audit.infrastructure.models import AuditLogModel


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
