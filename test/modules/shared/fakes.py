from app.modules.shared.application.interfaces import IUnitOfWork


class InMemoryUnitOfWork(IUnitOfWork):
    """
    IUnitOfWork that saves nothing: it only counts the calls, so the use case
    tests can check without PostgreSQL that it commits once when everything
    works, and rolls back (and doesn't commit) when a step fails.
    """

    def __init__(self) -> None:
        self.commits = 0
        self.rollbacks = 0

    async def commit(self) -> None:
        self.commits += 1

    async def rollback(self) -> None:
        self.rollbacks += 1
