from typing import Protocol
from uuid import UUID

from app.modules.incident.domain.entities import Incident, IncidentList
from app.modules.incident.domain.enums import IncidentStatus
from app.modules.shared.domain.entities import Pagination


class IIncidentRepository(Protocol):
    async def create(self, incident: Incident) -> Incident:
        """
        Store a new incident and return it with id, created_at and updated_at
        filled by the database. Only flushes: the use case commits.
        """
        ...

    async def get_by_id(self, incident_id: UUID) -> Incident | None:
        """
        Return the active incident with this id, or None if it doesn't exist
        or is inactive.
        """
        ...

    async def get_filtered(
        self, pagination: Pagination, status: IncidentStatus | None = None
    ) -> IncidentList:
        """
        Return a page of active incidents sorted by created_at. A filter left
        as None is not applied.
        """
        ...
