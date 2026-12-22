from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.modules.alert.domain.entities import Alert, AlertList
from app.modules.alert.domain.enums import AlertSeverity, AlertStatus
from app.modules.shared.domain.entities import Pagination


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

    async def get_filtered(
        self,
        pagination: Pagination,
        status: AlertStatus | None = None,
        severity: AlertSeverity | None = None,
        assigned_to: UUID | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> AlertList:
        """
        Retrieve a page of alerts matching the provided filters. A filter left
        as None is not applied. Dates filter on created_at.
        """
        ...
