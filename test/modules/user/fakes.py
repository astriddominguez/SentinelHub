from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.modules.user.application.interfaces import IUserRepository
from app.modules.user.domain.entities import User


class InMemoryUserRepository(IUserRepository):
    """
    IUserRepository kept in a dict, for tests that don't need PostgreSQL.
    """

    def __init__(self) -> None:
        self.users: dict[UUID, User] = {}

    async def create(self, user: User) -> User:
        now = datetime.now(UTC)
        created = replace(user, id=uuid4(), created_at=now, updated_at=now)
        self.users[created.id] = created
        return created

    async def exists_by_email(self, user: User) -> bool:
        return any(u.email == user.email and u.is_active for u in self.users.values())

    async def get_by_id(self, user: User) -> User | None:
        saved = self.users.get(user.id)
        if saved is None or not saved.is_active:
            return None
        return saved

    async def get_by_email(self, user: User) -> User | None:
        return next(
            (u for u in self.users.values() if u.email == user.email and u.is_active),
            None,
        )
