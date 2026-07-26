"""Shared FastAPI dependencies belong here."""

from collections.abc import Generator
from http import HTTPStatus
from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.user import User
from app.services.auth import AuthService, InvalidCredentialsError

bearer_scheme = HTTPBearer(auto_error=False)


# 为一次 FastAPI 请求创建一份数据库 Session；请求结束后关闭 Session 并归还连接。
def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


DbSession = Annotated[Session, Depends(get_db)]
BearerCredentials = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)]


def get_current_user(
    credentials: BearerCredentials,
    db: DbSession,
) -> User:
    if credentials is None:
        raise _authentication_error()

    try:
        return AuthService(db).get_user_from_token(credentials.credentials)
    except InvalidCredentialsError as exc:
        raise _authentication_error() from exc


def get_active_user(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    if not current_user.is_active:
        raise HTTPException(
            status_code=HTTPStatus.FORBIDDEN,
            detail="inactive user",
        )

    return current_user


def _authentication_error() -> HTTPException:
    return HTTPException(
        status_code=HTTPStatus.UNAUTHORIZED,
        detail="invalid or missing access token",
        headers={"WWW-Authenticate": "Bearer"},
    )
