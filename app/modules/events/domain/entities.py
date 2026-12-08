from dataclasses import dataclass, field
from datetime import UTC, datetime
from ipaddress import IPv4Address, IPv6Address, ip_address
from typing import Any
from uuid import UUID, uuid4

from app.modules.events.domain.enums import EventType
from app.modules.shared.domain.entities import DomainErrors, PaginatedList


@dataclass(kw_only=True, slots=True)
class Event:
    id: UUID = field(default_factory=uuid4)
    type: EventType
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    user: str
    source_ip: IPv4Address | IPv6Address | str | None = field(default=None)
    country: str | None = field(default=None)
    details: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        errors: list[str] = []

        if isinstance(self.source_ip, str):
            try:
                self.source_ip = ip_address(self.source_ip)
            except ValueError:
                errors.append("Source IP is not a valid address")

        if self.timestamp.tzinfo is None:
            errors.append("Timestamp must contain a time zone")

        if self.country:
            if len(self.country) == 2 and self.country.isalpha():
                self.country = self.country.upper()
            else:
                errors.append("Country must have length 2")

        if not self.user.strip():
            errors.append("User can't be empty")

        if errors:
            raise DomainErrors(errors)


@dataclass(kw_only=True, slots=True)
class EventList(PaginatedList):
    items: list[Event] = field(default_factory=list)
