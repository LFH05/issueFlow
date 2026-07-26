from http import HTTPStatus

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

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


def register_user(db_client: TestClient, **overrides: object) -> dict[str, object]:
    response = db_client.post("/api/users", json=registration_payload(**overrides))
    assert response.status_code == HTTPStatus.CREATED
    return response.json()


def test_login_with_username_returns_access_token(db_client: TestClient) -> None:
    register_user(db_client)

    response = db_client.post(
        "/api/auth/login",
        json={"identifier": "alice", "password": "correct-horse"},
    )

    assert response.status_code == HTTPStatus.OK
    body = response.json()
    assert body["access_token"]
    assert body["token_type"] == "bearer"
    assert body["expires_in"] > 0


def test_login_with_email_returns_access_token(db_client: TestClient) -> None:
    register_user(db_client)

    response = db_client.post(
        "/api/auth/login",
        json={"identifier": "ALICE@EXAMPLE.COM", "password": "correct-horse"},
    )

    assert response.status_code == HTTPStatus.OK
    assert response.json()["access_token"]


def test_login_rejects_wrong_password(db_client: TestClient) -> None:
    register_user(db_client)

    response = db_client.post(
        "/api/auth/login",
        json={"identifier": "alice", "password": "wrong-password"},
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json() == {"detail": "invalid username/email or password"}
    assert response.headers["www-authenticate"] == "Bearer"


def test_login_rejects_missing_user(db_client: TestClient) -> None:
    response = db_client.post(
        "/api/auth/login",
        json={"identifier": "missing", "password": "correct-horse"},
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json() == {"detail": "invalid username/email or password"}


def test_login_rejects_inactive_user(
    db_client: TestClient,
    db_session: Session,
) -> None:
    register_user(db_client)
    user = UserRepository(db_session).get_by_username("alice")
    assert user is not None
    user.is_active = False
    db_session.commit()

    response = db_client.post(
        "/api/auth/login",
        json={"identifier": "alice", "password": "correct-horse"},
    )

    assert response.status_code == HTTPStatus.FORBIDDEN
    assert response.json() == {"detail": "inactive user"}


def test_me_returns_current_user_without_sensitive_fields(db_client: TestClient) -> None:
    created_user = register_user(db_client)
    login_response = db_client.post(
        "/api/auth/login",
        json={"identifier": "alice", "password": "correct-horse"},
    )
    token = login_response.json()["access_token"]

    response = db_client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == HTTPStatus.OK
    body = response.json()
    assert body["id"] == created_user["id"]
    assert body["username"] == "alice"
    assert body["email"] == "alice@example.com"
    assert "password" not in body
    assert "password_hash" not in body


def test_me_rejects_missing_token(db_client: TestClient) -> None:
    response = db_client.get("/api/auth/me")

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.headers["www-authenticate"] == "Bearer"


def test_me_rejects_invalid_token(db_client: TestClient) -> None:
    response = db_client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer not-a-token"},
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED


def test_me_rejects_inactive_user(
    db_client: TestClient,
    db_session: Session,
) -> None:
    register_user(db_client)
    login_response = db_client.post(
        "/api/auth/login",
        json={"identifier": "alice", "password": "correct-horse"},
    )
    token = login_response.json()["access_token"]
    user = UserRepository(db_session).get_by_username("alice")
    assert user is not None
    user.is_active = False
    db_session.commit()

    response = db_client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == HTTPStatus.FORBIDDEN
    assert response.json() == {"detail": "inactive user"}
