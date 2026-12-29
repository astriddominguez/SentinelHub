from typing import Protocol


class IUnitOfWork(Protocol):
    """
    One transaction shared by every repository used in a request: what they do
    is saved together or discarded together (e.g. an alert change and its
    audit log entry).

    The use case controls it: it calls commit when every step went well. The
    repositories only flush (send the changes without saving them for good),
    and never commit, so they can't save half of the work on their own.
    """

    async def commit(self) -> None:
        """
        Commit the current transaction: save for good every change the
        repositories made in it.
        """
        ...

    async def rollback(self) -> None:
        """
        Roll back the current transaction: discard every uncommitted change.
        Called by the use case when a step fails.
        """
        ...
