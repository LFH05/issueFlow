from typing import Literal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.auth import UserRegistration

ConflictField = Literal["username", "email"]


class UserRegistrationConflictError(ValueError):
    def __init__(self, field: ConflictField | None = None) -> None:
        self.field = field
        message = f"{field} already exists" if field else "username or email already exists"
        super().__init__(message)


class UserService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)

    def register(self, registration: UserRegistration) -> User:
        if self.users.get_by_username(registration.username) is not None:
            raise UserRegistrationConflictError("username")

        if self.users.get_by_email(registration.email) is not None:
            raise UserRegistrationConflictError("email")

        try:
            user = self.users.add(
                username=registration.username,
                email=registration.email,
                display_name=registration.display_name,
                password_hash=hash_password(registration.password),
            )
            self.db.commit()
            self.db.refresh(user)
        except IntegrityError as exc:
            self.db.rollback()
            raise UserRegistrationConflictError(_conflict_field_from_integrity_error(exc)) from exc
        except Exception:
            self.db.rollback()
            raise

        return user


def _conflict_field_from_integrity_error(error: IntegrityError) -> ConflictField | None:
    error_text = str(error.orig).lower()

    if "username" in error_text:
        return "username"
    if "email" in error_text:
        return "email"

    return None
