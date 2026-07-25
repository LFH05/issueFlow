import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import verify_password
from app.repositories.user import UserRepository
from app.schemas.auth import UserRegistration
from app.services.user import UserRegistrationConflictError, UserService


def registration_data(**overrides: object) -> dict[str, object]:
    data: dict[str, object] = {
        "username": "alice",
        "email": "alice@example.com",
        "display_name": "Alice",
        "password": "correct-horse",
        "password_confirm": "correct-horse",
    }
    data.update(overrides)
    return data


def make_registration(**overrides: object) -> UserRegistration:
    return UserRegistration.model_validate(registration_data(**overrides))


def test_register_creates_committed_user_with_hashed_password(db_session: Session) -> None:
    service = UserService(db_session)

    user = service.register(make_registration())

    assert user.username == "alice"
    assert user.email == "alice@example.com"
    assert user.display_name == "Alice"
    assert user.password_hash != "correct-horse"
    assert verify_password("correct-horse", user.password_hash)

    db_session.rollback()

    repository = UserRepository(db_session)
    persisted_user = repository.get_by_username("alice")

    assert persisted_user is not None
    assert persisted_user.id == user.id


@pytest.mark.parametrize(
    ("existing_overrides", "new_overrides", "field"),
    [
        (
            {},
            {"email": "new-alice@example.com"},
            "username",
        ),
        (
            {},
            {"username": "new-alice"},
            "email",
        ),
    ],
    ids=["duplicate-username", "duplicate-email"],
)
def test_register_rejects_duplicate_username_or_email(
    db_session: Session,
    existing_overrides: dict[str, object],
    new_overrides: dict[str, object],
    field: str,
) -> None:
    service = UserService(db_session)
    existing_user = service.register(make_registration(**existing_overrides))

    with pytest.raises(UserRegistrationConflictError) as error:
        service.register(make_registration(**new_overrides))

    assert error.value.field == field

    repository = UserRepository(db_session)
    assert repository.get_by_username(existing_user.username) is not None

    if field == "username":
        assert repository.get_by_email(str(new_overrides["email"])) is None
    else:
        assert repository.get_by_username(str(new_overrides["username"])) is None


def test_register_rolls_back_when_unique_constraint_is_hit_concurrently(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rollback_was_called = False
    original_rollback = db_session.rollback

    def tracked_rollback() -> None:
        nonlocal rollback_was_called
        rollback_was_called = True
        original_rollback()

    def raise_integrity_error(*args: object, **kwargs: object) -> None:
        raise IntegrityError(
            "insert user",
            {},
            Exception('duplicate key value violates unique constraint "users_username_key"'),
        )

    monkeypatch.setattr(db_session, "rollback", tracked_rollback)
    monkeypatch.setattr(UserRepository, "add", raise_integrity_error)

    service = UserService(db_session)

    with pytest.raises(UserRegistrationConflictError) as error:
        service.register(make_registration())

    assert error.value.field == "username"
    assert rollback_was_called is True
