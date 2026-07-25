import pytest
from pydantic import ValidationError

from app.schemas.auth import UserRegistration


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


def test_registration_normalizes_text_fields() -> None:
    registration = UserRegistration.model_validate(
        registration_data(
            username="  ALICE  ",
            email="  ALICE@EXAMPLE.COM  ",
            display_name="  Alice Example  ",
        )
    )

    assert registration.username == "alice"
    assert registration.email == "alice@example.com"
    assert registration.display_name == "Alice Example"


def test_blank_display_name_becomes_none() -> None:
    registration = UserRegistration.model_validate(registration_data(display_name="   "))

    assert registration.display_name is None


@pytest.mark.parametrize("username", ["ab", "a" * 51, "   "])
def test_registration_rejects_invalid_username_length(username: str) -> None:
    with pytest.raises(ValidationError):
        UserRegistration.model_validate(registration_data(username=username))


def test_registration_rejects_invalid_email() -> None:
    with pytest.raises(ValidationError):
        UserRegistration.model_validate(registration_data(email="not-an-email"))


@pytest.mark.parametrize("username", ["alice!", "alice@example", "alice space"])
def test_registration_rejects_invalid_username_characters(username: str) -> None:
    with pytest.raises(ValidationError):
        UserRegistration.model_validate(registration_data(username=username))


@pytest.mark.parametrize("password", ["short", "a" * 129])
def test_registration_rejects_invalid_password_length(password: str) -> None:
    with pytest.raises(ValidationError):
        UserRegistration.model_validate(
            registration_data(password=password, password_confirm=password)
        )


def test_registration_rejects_mismatched_passwords() -> None:
    with pytest.raises(ValidationError, match="passwords do not match"):
        UserRegistration.model_validate(registration_data(password_confirm="different-password"))


def test_registration_rejects_display_name_over_limit() -> None:
    with pytest.raises(ValidationError):
        UserRegistration.model_validate(registration_data(display_name="a" * 101))
