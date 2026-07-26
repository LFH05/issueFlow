import pytest
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password
from app.repositories.user import UserRepository
from app.services import auth as auth_module
from app.services.auth import AuthService, InactiveUserError, InvalidCredentialsError


def create_user(
    db_session: Session,
    *,
    username: str = "alice",
    email: str = "alice@example.com",
    password: str = "correct-horse",
) -> object:
    repository = UserRepository(db_session)
    user = repository.add(
        username=username,
        email=email,
        password_hash=hash_password(password),
    )
    db_session.commit()
    db_session.refresh(user)
    return user


def test_authenticate_user_accepts_username_and_correct_password(
    db_session: Session,
) -> None:
    user = create_user(db_session)

    authenticated_user = AuthService(db_session).authenticate_user(
        "alice",
        "correct-horse",
    )

    assert authenticated_user.id == user.id


def test_authenticate_user_accepts_email_and_correct_password(
    db_session: Session,
) -> None:
    user = create_user(db_session)

    authenticated_user = AuthService(db_session).authenticate_user(
        "alice@example.com",
        "correct-horse",
    )

    assert authenticated_user.id == user.id


def test_authenticate_user_rejects_wrong_password(db_session: Session) -> None:
    create_user(db_session)

    with pytest.raises(InvalidCredentialsError):
        AuthService(db_session).authenticate_user("alice", "wrong-password")


def test_authenticate_user_verifies_dummy_hash_when_user_does_not_exist(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    verified_hashes: list[str] = []

    def track_verify_password(password: str, password_hash: str) -> bool:
        verified_hashes.append(password_hash)
        return False

    monkeypatch.setattr(auth_module, "verify_password", track_verify_password)

    with pytest.raises(InvalidCredentialsError):
        AuthService(db_session).authenticate_user("missing-user", "any-password")

    assert verified_hashes == [auth_module.DUMMY_PASSWORD_HASH]


def test_authenticate_user_rejects_inactive_user(db_session: Session) -> None:
    user = create_user(db_session)
    user.is_active = False
    db_session.commit()

    with pytest.raises(InactiveUserError):
        AuthService(db_session).authenticate_user("alice", "correct-horse")


def test_create_user_access_token_can_be_resolved_back_to_user(
    db_session: Session,
) -> None:
    user = create_user(db_session)
    service = AuthService(db_session)

    token = service.create_user_access_token(user)
    token_user = service.get_user_from_token(token)

    assert token_user.id == user.id


def test_get_user_from_token_rejects_unknown_user_id(db_session: Session) -> None:
    token = create_access_token("00000000-0000-0000-0000-000000000000")

    with pytest.raises(InvalidCredentialsError):
        AuthService(db_session).get_user_from_token(token)


def test_get_user_from_token_rejects_invalid_subject(db_session: Session) -> None:
    token = create_access_token("not-a-uuid")

    with pytest.raises(InvalidCredentialsError):
        AuthService(db_session).get_user_from_token(token)
