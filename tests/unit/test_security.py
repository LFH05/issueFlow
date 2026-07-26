from datetime import timedelta

import jwt
import pytest

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_password_does_not_store_plaintext() -> None:
    password = "correct-horse-battery-staple"

    hashed_password = hash_password(password)

    assert hashed_password != password
    assert password not in hashed_password


def test_hash_password_uses_argon2() -> None:
    hashed_password = hash_password("correct-horse-battery-staple")

    assert hashed_password.startswith("$argon2")


def test_hash_password_uses_a_random_salt() -> None:
    password = "correct-horse-battery-staple"

    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash


def test_hash_fits_user_model_column() -> None:
    hashed_password = hash_password("correct-horse-battery-staple")

    assert len(hashed_password) <= 255


def test_verify_password_accepts_correct_password() -> None:
    password = "correct-horse-battery-staple"
    hashed_password = hash_password(password)

    assert verify_password(password, hashed_password) is True


def test_verify_password_rejects_incorrect_password() -> None:
    hashed_password = hash_password("correct-horse-battery-staple")

    assert verify_password("wrong-password", hashed_password) is False


def test_verify_password_rejects_unknown_hash_format() -> None:
    assert verify_password("some-password", "not-a-valid-password-hash") is False


def test_create_access_token_contains_only_required_claims() -> None:
    token = create_access_token("user-123")

    payload = decode_access_token(token)

    assert payload["sub"] == "user-123"
    assert "iat" in payload
    assert "exp" in payload
    assert set(payload) == {"sub", "iat", "exp"}


def test_decode_access_token_rejects_expired_token() -> None:
    token = create_access_token("user-123", expires_delta=timedelta(seconds=-1))

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_decode_access_token_rejects_tampered_token() -> None:
    token = create_access_token("user-123")
    tampered_token = f"{token[:-1]}x"

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(tampered_token)
