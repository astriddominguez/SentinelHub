import uuid
from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.exc import DataError, IntegrityError

from app.modules.shared.domain.enums import Role
from app.modules.user.domain.enums import Gender
from app.modules.user.infrastructure.models import UserModel
from test.factories import make_user


def test_create_user(db_session):
    user = make_user(db_session, email="test@example.com")

    assert isinstance(user.id, uuid.UUID)
    assert user.email == "test@example.com"
    assert user.is_active is True
    assert user.created_at is not None


def test_user_default_role_is_viewer(db_session):
    user = UserModel(
        first_name="Test",
        last_name="User",
        preferred_name="Test",
        gender=Gender.OTHER,
        birthdate=date(1990, 1, 1),
        email="viewer@example.com",
        hashed_password="hashed_password",
    )
    db_session.add(user)
    db_session.flush()

    assert user.role == Role.VIEWER


def test_users_have_different_ids(db_session):
    user1 = make_user(db_session)
    user2 = make_user(db_session)

    assert user1.id != user2.id


def test_user_email_is_unique(db_session):
    make_user(db_session, email="test@example.com")

    with pytest.raises(IntegrityError):
        make_user(db_session, email="test@example.com")


def test_user_email_is_required(db_session):
    with pytest.raises(IntegrityError):
        make_user(db_session, email=None)


def test_user_email_max_length(db_session):
    with pytest.raises(DataError):
        make_user(db_session, email="a" * 256)


def test_hashed_password_is_required(db_session):
    with pytest.raises(IntegrityError):
        make_user(db_session, hashed_password=None)


def test_user_can_be_deactivated(db_session):
    user = make_user(db_session, is_active=False)

    assert user.is_active is False


def test_user_can_be_retrieved_by_email(db_session):
    user = make_user(db_session, email="test@example.com")

    result = db_session.execute(
        select(UserModel).where(UserModel.email == "test@example.com")
    ).scalar_one()

    assert result.id == user.id
