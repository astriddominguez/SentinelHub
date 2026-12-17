from app.modules.alert.domain.enums import AlertSeverity
from app.modules.detection.domain.value_objects import Detection, DetectionContext
from app.modules.events.domain.enums import EventType
from app.modules.shared.domain.enums import Role

PRIVILEGED_ROLE = Role.ADMIN.value


class PrivilegeEscalationRule:
    """permission_changed that grants the admin role → critical alert."""

    name = "privilege_escalation"

    def evaluate(self, context: DetectionContext) -> Detection | None:
        event = context.event

        if event.type != EventType.PERMISSION_CHANGED:
            return None

        if event.details.get("new_role") != PRIVILEGED_ROLE:
            return None

        return Detection(
            rule=self.name,
            severity=AlertSeverity.CRITICAL,
            subject=event.user,
            event_ids=(event.id,),
        )
