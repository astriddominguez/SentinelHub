from app.modules.alert.domain.enums import AlertSeverity
from app.modules.detection.domain.value_objects import Detection, DetectionContext
from app.modules.events.domain.enums import EventType


class UnusualAccessRule:
    """login_success from a country other than the user's usual one → medium alert."""

    name = "unusual_access"

    def evaluate(self, context: DetectionContext) -> Detection | None:
        event = context.event

        if event.type != EventType.LOGIN_SUCCESS:
            return None

        # Usual country not known yet (for example, a new user): firing here
        # would turn the first login of every user into an alert.
        if context.usual_country is None:
            return None

        # The country is optional in the event: nothing to compare.
        if event.country is None:
            return None

        # Event already stores its country in upper case; usual_country is only
        # checked to have 2 letters, so it is normalized before comparing.
        if event.country == context.usual_country.upper():
            return None

        return Detection(
            rule=self.name,
            severity=AlertSeverity.MEDIUM,
            subject=event.user,
            event_ids=(event.id,),
        )
