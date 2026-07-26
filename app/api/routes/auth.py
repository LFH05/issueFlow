from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_active_user, get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse
from app.schemas.user import UserRead
from app.services.auth import (
    AuthService,
    InactiveUserError,
    InvalidCredentialsError,
    access_token_expires_in_seconds,
)

router = APIRouter(prefix="/auth", tags=["auth"])
DbSession = Annotated[Session, Depends(get_db)]
ActiveUser = Annotated[User, Depends(get_active_user)]


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    db: DbSession,
) -> TokenResponse:
    try:
        service = AuthService(db)
        user = service.authenticate_user(payload.identifier, payload.password)
    except InvalidCredentialsError as exc:
        raise _invalid_credentials_error() from exc
    except InactiveUserError as exc:
        raise HTTPException(
            status_code=HTTPStatus.FORBIDDEN,
            detail="inactive user",
        ) from exc

    return TokenResponse(
        access_token=service.create_user_access_token(user),
        expires_in=access_token_expires_in_seconds(),
    )


@router.get("/me", response_model=UserRead)
async def read_current_user(current_user: ActiveUser) -> User:
    return current_user


def _invalid_credentials_error() -> HTTPException:
    return HTTPException(
        status_code=HTTPStatus.UNAUTHORIZED,
        detail="invalid username/email or password",
        headers={"WWW-Authenticate": "Bearer"},
    )
