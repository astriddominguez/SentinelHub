from datetime import date
from typing import Any
from uuid import uuid4

from sqlalchemy.orm import Session

from app.modules.shared.domain.enums import Role
from app.modules.user.domain.enums import Gender
from app.modules.user.infrastructure.models import UserModel


def make_user(db_session: Session, **overrides: Any) -> UserModel:
    """Create and flush a valid user. Any field can be overridden."""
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

    user = UserModel(**data)
    db_session.add(user)
    db_session.flush()
    return user
