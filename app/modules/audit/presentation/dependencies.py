from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.modules.audit.application.interfaces import IAuditRepository
from app.modules.audit.application.use_cases import AuditUseCases
from app.modules.audit.infrastructure.repositories import PostgresAuditRepository


def get_audit_repository(
    session: Annotated[AsyncSession, Depends(get_async_session)],
) -> IAuditRepository:
    return PostgresAuditRepository(session=session)


def get_audit_use_cases(
    repository: Annotated[IAuditRepository, Depends(get_audit_repository)],
) -> AuditUseCases:
    return AuditUseCases(repository=repository)
