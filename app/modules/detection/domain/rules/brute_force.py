from app.modules.alert.domain.enums import AlertSeverity
from app.modules.detection.domain.value_objects import Detection, DetectionContext
from app.modules.events.domain.enums import EventType

# More than MAX_FAILED_LOGINS failed logins of the same user within
# WINDOW_SECONDS fire the rule. The rule doesn't count: the use case keeps the
# counter in Redis, using WINDOW_SECONDS as its expiry, and passes the total in
# DetectionContext.failed_login_count.
MAX_FAILED_LOGINS = 5
WINDOW_SECONDS = 60


class BruteForceRule:
    """More than 5 login_failed of the same user in 60 seconds → high alert."""

    name = "brute_force"

    def evaluate(self, context: DetectionContext) -> Detection | None:
        event = context.event

        if event.type != EventType.LOGIN_FAILED:
            return None

        # "More than 5": the 5th failed login doesn't fire, the 6th does.
        # The 7th and later fire too; the use case won't create a second alert
        # while the first one is open.
        if context.failed_login_count <= MAX_FAILED_LOGINS:
            return None

        return Detection(
            rule=self.name,
            severity=AlertSeverity.HIGH,
            subject=event.user,
            event_ids=(event.id,),
        )
