from typing import Any

from app.modules.detection.domain.value_objects import DetectionContext
from app.modules.events.domain.entities import Event
from app.modules.events.domain.enums import EventType

USER = "jdoe"


def make_context(
    type_: EventType, details: dict[str, Any] | None = None, **context: Any
) -> DetectionContext:
    """Build a DetectionContext around an event of the given type.

    **context sets the other fields, for example failed_login_count=6.
    """
    event = Event(type=type_, user=USER, details=details or {})
    return DetectionContext(event=event, **context)
