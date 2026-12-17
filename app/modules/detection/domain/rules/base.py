from typing import Protocol

from app.modules.detection.domain.value_objects import Detection, DetectionContext


class DetectionRule(Protocol):
    """
    Contract every detection rule follows.

    Rules are pure domain logic: they don't read Redis or any database.
    Everything they need comes in the DetectionContext.
    """

    name: str

    def evaluate(self, context: DetectionContext) -> Detection | None:
        """Return a Detection if the rule fires for this context, or None."""
        ...
