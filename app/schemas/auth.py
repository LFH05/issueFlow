from typing import Self

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


class UserRegistration(BaseModel):
    """Validated and normalized input for creating a user account."""
    """用于创建用户账户的、已经过校验和标准化的输入数据。"""
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    display_name: str | None = Field(default=None, max_length=100)
    password: str = Field(min_length=8, max_length=128)
    password_confirm: str

    @field_validator("username", mode="before")
    @classmethod
    def normalize_username(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("display_name", mode="before")
    @classmethod
    def normalize_display_name(cls, value: object) -> object:
        if not isinstance(value, str):
            return value

        normalized = value.strip()
        return normalized or None

    @model_validator(mode="after")
    def passwords_match(self) -> Self:
        if self.password != self.password_confirm:
            raise ValueError("passwords do not match")
        return self
