import uuid

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.user import User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_username(self, username: str) -> User | None:
        statement = select(User).where(User.username == username)
        return self.db.scalar(statement)

    def get_by_email(self, email: str) -> User | None:
        statement = select(User).where(User.email == email)
        return self.db.scalar(statement)

    def get_by_username_or_email(self, identifier: str) -> User | None:
        statement = select(User).where(
            or_(User.username == identifier, User.email == identifier)
        )
        return self.db.scalar(statement)

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        statement = select(User).where(User.id == user_id)
        return self.db.scalar(statement)

    def add(
        self,
        *,
        username: str,
        email: str,
        password_hash: str,
        display_name: str | None = None,
    ) -> User:
        user = User(
            username=username,
            email=email,
            display_name=display_name,
            password_hash=password_hash,
        )

        self.db.add(user)
        self.db.flush()
        self.db.refresh(user)
        return user

