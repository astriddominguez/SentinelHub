from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.shared.application.interfaces import IUnitOfWork


class SQLAlchemyUnitOfWork(IUnitOfWork):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def commit(self) -> None:
        await self._session.commit()
        # After the commit: the message only appears if it worked. If it fails,
        # the error goes up to the use case, which rolls back and logs it.
        logger.debug("Transaction committed.")

    async def rollback(self) -> None:
        await self._session.rollback()
        # warning, not debug: a rollback means a step failed and work was
        # discarded. The error itself is logged by the use case.
        logger.warning("Transaction rolled back.")
