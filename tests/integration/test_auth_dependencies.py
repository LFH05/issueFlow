from http import HTTPStatus

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.api.deps import get_active_user, get_current_user
from app.core.security import create_access_token, hash_password
from app.repositories.user import UserRepository


def create_user(db_session: Session):
    repository = UserRepository(db_session)
    user = repository.add(
        username="alice",
        email="alice@example.com",
        password_hash=hash_password("correct-horse"),
    )
    db_session.commit()
    db_session.refresh(user)
    return user


def bearer_credentials(token: str) -> HTTPAuthorizationCredentials:
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


def test_get_current_user_rejects_missing_credentials(db_session: Session) -> None:
    with pytest.raises(HTTPException) as error:
        get_current_user(None, db_session)

    assert error.value.status_code == HTTPStatus.UNAUTHORIZED
    assert error.value.headers == {"WWW-Authenticate": "Bearer"}


def test_get_current_user_rejects_invalid_token(db_session: Session) -> None:
    with pytest.raises(HTTPException) as error:
        get_current_user(bearer_credentials("not-a-token"), db_session)

    assert error.value.status_code == HTTPStatus.UNAUTHORIZED
    assert error.value.headers == {"WWW-Authenticate": "Bearer"}


def test_get_current_user_returns_token_user(db_session: Session) -> None:
    user = create_user(db_session)
    token = create_access_token(str(user.id))

    current_user = get_current_user(bearer_credentials(token), db_session)

    assert current_user.id == user.id


def test_get_active_user_returns_active_user(db_session: Session) -> None:
    user = create_user(db_session)

    active_user = get_active_user(user)

    assert active_user.id == user.id


def test_get_active_user_rejects_inactive_user(db_session: Session) -> None:
    user = create_user(db_session)
    user.is_active = False

    with pytest.raises(HTTPException) as error:
        get_active_user(user)

    assert error.value.status_code == HTTPStatus.FORBIDDEN
    assert error.value.detail == "inactive user"
