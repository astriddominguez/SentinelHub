from datetime import date
from typing import Any
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

# Imported from app.core.models, which registers every model: UserModel has
# relationships to other modules' models, which must be loaded too.
from app.core.models import UserModel
from app.modules.shared.domain.enums import Role
from app.modules.user.domain.enums import Gender


def _user_data(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "first_name": "Test",
        "last_name": "User",
        "preferred_name": "Test",
        "gender": Gender.OTHER,
        "birthdate": date(1990, 1, 1),
        "email": f"{uuid4()}@example.com",
        "hashed_password": "hashed_password",
        "role": Role.ANALYST,
    }
    data.update(overrides)
    return data


def make_user(db_session: Session, **overrides: Any) -> UserModel:
    """Create and flush a valid user. Any field can be overridden."""
    user = UserModel(**_user_data(**overrides))
    db_session.add(user)
    db_session.flush()
    return user


async def make_user_async(
    async_db_session: AsyncSession, **overrides: Any
) -> UserModel:
    """Like make_user, for tests that use AsyncSession."""
    user = UserModel(**_user_data(**overrides))
    async_db_session.add(user)
    await async_db_session.flush()
    return user
