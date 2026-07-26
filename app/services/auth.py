import uuid

import jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.auth import TokenPayload

DUMMY_PASSWORD_HASH = hash_password("dummy-password-for-missing-users")


class InvalidCredentialsError(ValueError):
    pass


class InactiveUserError(ValueError):
    pass


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)

    def authenticate_user(self, identifier: str, password: str) -> User:
        user = self.users.get_by_username_or_email(identifier)
        password_hash = user.password_hash if user is not None else DUMMY_PASSWORD_HASH

        if not verify_password(password, password_hash) or user is None:
            raise InvalidCredentialsError("invalid username/email or password")

        if not user.is_active:
            raise InactiveUserError("inactive user")

        return user

    def create_user_access_token(self, user: User) -> str:
        return create_access_token(str(user.id))

    def get_user_from_token(self, token: str) -> User:
        try:
            payload = TokenPayload.model_validate(decode_access_token(token))
            user_id = uuid.UUID(payload.sub)
        except (ValueError, jwt.InvalidTokenError) as exc:
            raise InvalidCredentialsError("invalid access token") from exc

        user = self.users.get_by_id(user_id)

        if user is None:
            raise InvalidCredentialsError("invalid access token")

        return user

def access_token_expires_in_seconds() -> int:
    return settings.access_token_expire_minutes * 60
