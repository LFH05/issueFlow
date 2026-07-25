from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import verify_password
from app.repositories.user import UserRepository


def registration_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "username": "alice",
        "email": "alice@example.com",
        "display_name": "Alice",
        "password": "correct-horse",
        "password_confirm": "correct-horse",
    }
    payload.update(overrides)
    return payload


def test_register_user_returns_201_and_public_user(
    db_client: TestClient,
    db_session: Session,
) -> None:
    response = db_client.post(
        "/api/users",
        json=registration_payload(username="  ALICE  ", email="  ALICE@EXAMPLE.COM  "),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "alice"
    assert body["email"] == "alice@example.com"
    assert body["display_name"] == "Alice"
    assert body["is_active"] is True
    assert "id" in body
    assert "created_at" in body
    assert "updated_at" in body
    assert "password" not in body
    assert "password_hash" not in body

    user = UserRepository(db_session).get_by_username("alice")
    assert user is not None
    assert user.password_hash != "correct-horse"
    assert verify_password("correct-horse", user.password_hash)


def test_register_user_rejects_invalid_payload(db_client: TestClient) -> None:
    response = db_client.post(
        "/api/users",
        json=registration_payload(email="not-an-email", password="short", password_confirm="short"),
    )

    assert response.status_code == 422


def test_register_user_rejects_duplicate_username(db_client: TestClient) -> None:
    first_response = db_client.post("/api/users", json=registration_payload())

    response = db_client.post(
        "/api/users",
        json=registration_payload(email="other@example.com"),
    )

    assert first_response.status_code == 201
    assert response.status_code == 409
    assert response.json() == {"detail": "username already exists"}


def test_register_user_rejects_duplicate_email(db_client: TestClient) -> None:
    first_response = db_client.post("/api/users", json=registration_payload())

    response = db_client.post(
        "/api/users",
        json=registration_payload(username="other"),
    )

    assert first_response.status_code == 201
    assert response.status_code == 409
    assert response.json() == {"detail": "email already exists"}
