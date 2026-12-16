from typing import Protocol
from uuid import UUID

from app.modules.alert.domain.entities import Alert


class IAlertRepository(Protocol):
    """
    Contract for alert persistence and retrieval.
    """

    # CREATE
    async def create(self, alert: Alert) -> Alert:
        """Create an alert. The returned alert has its id and dates set."""
        ...

    # READ
    async def get_by_id(self, alert_id: UUID) -> Alert | None:
        """Retrieve an alert by its ID, or None if it does not exist."""
        ...

    async def get_open_by_rule_and_subject(
        self, rule: str, subject: str
    ) -> Alert | None:
        """
        Retrieve the open alert (status NEW or IN_REVIEW) that the given rule
        raised for the given subject, or None if there is none.

        Used to avoid duplicates: while an alert is open, a new detection for
        the same rule and subject must not create another one. Resolved and
        false positive alerts are not open, so a new attack creates a new alert.
        """
        ...
