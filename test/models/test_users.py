import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, DataError

from app.models.users import User


def test_create_user(db_session):
    user = User(
        email="test@example.com",
        password_hash="hashed_password"
    )

    db_session.add(user)
    db_session.flush()

    assert isinstance(user.id, uuid.UUID)
    assert user.email == "test@example.com"
    assert user.is_active is True
    assert user.failed_login_attempts == 0
    assert user.created_at is not None

def test_users_have_different_ids(db_session):
    user1 = User(
        email="first@example.com",
        password_hash="hash1"
    )

    user2 = User(
        email="second@example.com",
        password_hash="hash2"
    )

    db_session.add_all([user1, user2])
    db_session.flush()

    assert user1.id != user2.id


def test_user_email_is_unique(db_session):
    user1 = User(
        email="test@example.com",
        password_hash="hash1"
    )

    user2 = User(
        email="test@example.com",
        password_hash="hash2"
    )

    db_session.add(user1)
    db_session.flush()

    db_session.add(user2)

    with pytest.raises(IntegrityError):
        db_session.flush()

    db_session.rollback()


def test_user_email_is_required(db_session):
    user = User(
        password_hash="hashed_password"
    )

    db_session.add(user)

    with pytest.raises(IntegrityError):
        db_session.flush()

def test_user_email_max_length(db_session):
    user = User(
        email="a" * 256,
        password_hash="hashed_password"
    )

    db_session.add(user)

    with pytest.raises(DataError):
        db_session.flush()

def test_password_hash_is_required(db_session):
    user = User(email="test@example.com")

    db_session.add(user)

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_failed_login_attempts_cannot_be_negative(db_session):
    user = User(
        email="test@example.com",
        password_hash="hashed_password",
        failed_login_attempts=-1
    )

    db_session.add(user)

    with pytest.raises(IntegrityError):
        db_session.flush()

def test_failed_login_attempts_can_be_updated(db_session):
    user = User(
        email="test@example.com",
        password_hash="hashed_password"
    )

    db_session.add(user)
    db_session.flush()

    user.failed_login_attempts += 1
    db_session.flush()

    assert user.failed_login_attempts == 1


def test_user_can_be_deactivated(db_session):
    user = User(
        email="test@example.com",
        password_hash="hashed_password",
        is_active=False
    )

    db_session.add(user)
    db_session.flush()

    assert user.is_active is False


def test_user_can_be_retrieved_by_email(db_session):
    user = User(
        email="test@example.com",
        password_hash="hashed_password"
    )

    db_session.add(user)
    db_session.flush()

    result = db_session.execute(
        select(User).where(User.email == "test@example.com")
    ).scalar_one()

    assert result.id == user.id