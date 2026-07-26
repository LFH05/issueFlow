import uuid

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.repositories.user import UserRepository


def test_get_by_username_returns_none_when_user_does_not_exist(
    db_session: Session,
) -> None:
    repository = UserRepository(db_session)

    assert repository.get_by_username("missing-user") is None


def test_get_by_email_returns_none_when_user_does_not_exist(
    db_session: Session,
) -> None:
    repository = UserRepository(db_session)

    assert repository.get_by_email("missing@example.com") is None


def test_add_creates_user_without_committing(db_session: Session) -> None:
    repository = UserRepository(db_session)

    user = repository.add(
        username="alice",
        email="alice@example.com",
        display_name="Alice",
        password_hash="hashed-password",
    )

    assert isinstance(user.id, uuid.UUID)
    assert user.username == "alice"
    assert user.email == "alice@example.com"
    assert user.display_name == "Alice"
    assert user.password_hash == "hashed-password"
    assert user.is_active is True
    assert user.is_superuser is False
    assert user.created_at.tzinfo is not None
    assert user.updated_at.tzinfo is not None

    db_session.rollback()

    assert repository.get_by_username("alice") is None


def test_get_by_username_returns_created_user(db_session: Session) -> None:
    repository = UserRepository(db_session)
    created_user = repository.add(
        username="bob",
        email="bob@example.com",
        password_hash="hashed-password",
    )

    found_user = repository.get_by_username("bob")

    assert found_user is not None
    assert found_user.id == created_user.id


def test_get_by_email_returns_created_user(db_session: Session) -> None:
    repository = UserRepository(db_session)
    created_user = repository.add(
        username="charlie",
        email="charlie@example.com",
        password_hash="hashed-password",
    )

    found_user = repository.get_by_email("charlie@example.com")

    assert found_user is not None
    assert found_user.id == created_user.id


def test_get_by_username_or_email_returns_created_user_by_username(
    db_session: Session,
) -> None:
    repository = UserRepository(db_session)
    created_user = repository.add(
        username="diana",
        email="diana@example.com",
        password_hash="hashed-password",
    )

    found_user = repository.get_by_username_or_email("diana")

    assert found_user is not None
    assert found_user.id == created_user.id


def test_get_by_username_or_email_returns_created_user_by_email(
    db_session: Session,
) -> None:
    repository = UserRepository(db_session)
    created_user = repository.add(
        username="eric",
        email="eric@example.com",
        password_hash="hashed-password",
    )

    found_user = repository.get_by_username_or_email("eric@example.com")

    assert found_user is not None
    assert found_user.id == created_user.id


def test_get_by_username_or_email_returns_none_when_user_does_not_exist(
    db_session: Session,
) -> None:
    repository = UserRepository(db_session)

    assert repository.get_by_username_or_email("missing@example.com") is None


def test_get_by_id_returns_created_user(db_session: Session) -> None:
    repository = UserRepository(db_session)
    created_user = repository.add(
        username="frank",
        email="frank@example.com",
        password_hash="hashed-password",
    )

    found_user = repository.get_by_id(created_user.id)

    assert found_user is not None
    assert found_user.id == created_user.id


def test_get_by_id_returns_none_when_user_does_not_exist(db_session: Session) -> None:
    repository = UserRepository(db_session)

    assert repository.get_by_id(uuid.uuid4()) is None


@pytest.mark.parametrize(
    ("first_username", "first_email", "second_username", "second_email"),
    [
        (
            "duplicate",
            "first@example.com",
            "duplicate",
            "second@example.com",
        ),
        (
            "first-user",
            "duplicate@example.com",
            "second-user",
            "duplicate@example.com",
        ),
    ],
    ids=["duplicate-username", "duplicate-email"],
)
def test_add_raises_integrity_error_for_duplicate_unique_fields(
    db_session: Session,
    first_username: str,
    first_email: str,
    second_username: str,
    second_email: str,
) -> None:
    repository = UserRepository(db_session)
    repository.add(
        username=first_username,
        email=first_email,
        password_hash="first-hash",
    )

    with pytest.raises(IntegrityError):
        repository.add(
            username=second_username,
            email=second_email,
            password_hash="second-hash",
        )

    db_session.rollback()
