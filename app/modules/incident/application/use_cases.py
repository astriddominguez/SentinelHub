from uuid import UUID

from loguru import logger

from app.modules.alert.application.interfaces import IAlertRepository
from app.modules.alert.domain.entities import Alert, InvalidAlertGrouping
from app.modules.audit.application.interfaces import IAuditRepository
from app.modules.audit.domain.entities import AuditLog
from app.modules.audit.domain.enums import AuditAction, AuditEntity
from app.modules.incident.application.exceptions import (
    IncidentAlertConflictException,
    IncidentAlertNotFoundException,
    IncidentException,
    IncidentIdNotFoundException,
)
from app.modules.incident.application.interfaces import IIncidentRepository
from app.modules.incident.domain.entities import Incident, IncidentList
from app.modules.incident.domain.enums import IncidentStatus
from app.modules.shared.application.exceptions import (
    DomainException,
    StandardException,
)
from app.modules.shared.application.interfaces import IUnitOfWork
from app.modules.shared.domain.entities import DomainError, Pagination


class IncidentUseCases:
    """Read-only use cases of incidents."""

    def __init__(self, repository: IIncidentRepository) -> None:
        self.repository = repository

    async def get_by_id(self, incident_id: UUID) -> Incident:
        try:
            logger.debug("Initializing get incident by id use case.")

            incident = await self.repository.get_by_id(incident_id)
            if incident is None:
                raise IncidentIdNotFoundException(incident_id=str(incident_id))

            return incident
        except StandardException:
            raise
        except DomainError as e:
            raise DomainException(e)
        except Exception as e:
            logger.opt(exception=e).error(
                "An unexpected error occurred during the get incident by id use case."
            )
            raise IncidentException()

    async def get_all(
        self, pagination: Pagination, status: IncidentStatus | None = None
    ) -> IncidentList:
        try:
            logger.debug("Initializing get all incidents use case.")
            return await self.repository.get_filtered(
                pagination=pagination, status=status
            )
        except StandardException:
            raise
        except DomainError as e:
            raise DomainException(e)
        except Exception as e:
            logger.opt(exception=e).error(
                "An unexpected error occurred during the get all incidents use case."
            )
            raise IncidentException()


class CreateIncident:
    """
    Create an incident and group alerts into it. The incident, the alerts and
    their audit log entries are saved in one transaction: if anything fails,
    nothing is saved.
    """

    def __init__(
        self,
        incident_repository: IIncidentRepository,
        alert_repository: IAlertRepository,
        audit_repository: IAuditRepository,
        unit_of_work: IUnitOfWork,
    ) -> None:
        self.incident_repository = incident_repository
        self.alert_repository = alert_repository
        self.audit_repository = audit_repository
        self.unit_of_work = unit_of_work

    async def create(
        self,
        title: str,
        performed_by: UUID,
        description: str | None = None,
        alert_ids: list[UUID] | None = None,
    ) -> Incident:
        try:
            logger.debug("Initializing create incident use case.")

            # The entity validates the title and the description first
            incident = Incident(
                title=title, description=description, created_by=performed_by
            )

            # Load every alert before saving anything. dict.fromkeys removes
            # repeated ids and keeps the order.
            alerts: list[Alert] = []
            for alert_id in dict.fromkeys(alert_ids or []):
                alert = await self.alert_repository.get_by_id(alert_id)
                if alert is None:
                    raise IncidentAlertNotFoundException(alert_id=str(alert_id))
                alerts.append(alert)

            created = await self.incident_repository.create(incident)

            audit_logs = [
                AuditLog(
                    user_id=performed_by,
                    action=AuditAction.INCIDENT_CREATED,
                    entity=AuditEntity.INCIDENT,
                    entity_id=str(created.id),
                    old_value=None,
                    new_value={
                        "title": created.title,
                        "description": created.description,
                        "alert_ids": [str(alert.id) for alert in alerts],
                    },
                )
            ]

            for alert in alerts:
                # The entity checks the rule: an alert belongs to one incident
                alert.attach_to_incident(created.id)
                await self.alert_repository.update(alert)
                audit_logs.append(
                    AuditLog(
                        user_id=performed_by,
                        action=AuditAction.ALERT_GROUPED,
                        entity=AuditEntity.ALERT,
                        entity_id=str(alert.id),
                        old_value={"incident_id": None},
                        new_value={"incident_id": str(created.id)},
                    )
                )

            for audit_log in audit_logs:
                await self.audit_repository.create(audit_log)

            await self.unit_of_work.commit()

            logger.debug(
                f"Create incident use case completed. Incident {created.id} with {len(alerts)} alert(s)."
            )
            return created
        except StandardException:
            await self.unit_of_work.rollback()
            raise
        except InvalidAlertGrouping as e:
            # Before DomainError: it is one too, but it answers 409, not 400
            await self.unit_of_work.rollback()
            raise IncidentAlertConflictException(e)
        except DomainError as e:
            await self.unit_of_work.rollback()
            raise DomainException(e)
        except Exception as e:
            await self.unit_of_work.rollback()
            logger.opt(exception=e).error(
                "An unexpected error occurred during the create incident use case."
            )
            raise IncidentException()
