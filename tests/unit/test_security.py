from app.core.security import hash_password, verify_password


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
