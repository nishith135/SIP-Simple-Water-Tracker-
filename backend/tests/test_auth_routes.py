from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import ALGORITHM
from app.models.user import User
from tests.conftest import TEST_JWT_SECRET


def test_post_auth_google_first_time_sign_in(client: TestClient) -> None:
    claims = {
        "email": "alex@example.com",
        "email_verified": True,
        "name": "Alex",
    }

    with patch(
        "app.services.auth_service.google_id_token.verify_oauth2_token",
        return_value=claims,
    ):
        response = client.post(
            "/auth/google",
            json={"id_token": "valid-google-token", "timezone": "America/New_York"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["token_type"] == "bearer"
    assert isinstance(data["access_token"], str) and data["access_token"]
    assert data["user"]["email"] == "alex@example.com"
    assert data["user"]["name"] == "Alex"
    assert data["user"]["daily_goal_ml"] == 2500
    assert data["user"]["timezone"] == "America/New_York"
    assert data["user"]["reminder_enabled"] is False
    assert data["user"]["reminder_start"] == "08:00:00"
    assert data["user"]["reminder_end"] == "22:00:00"
    assert data["user"]["reminder_interval_min"] == 120
    assert data["user"]["created_at"]


def test_post_auth_google_invalid_token_returns_401(
    client: TestClient,
    db_session: Session,
) -> None:
    with patch(
        "app.services.auth_service.google_id_token.verify_oauth2_token",
        side_effect=ValueError("Invalid token"),
    ):
        response = client.post(
            "/auth/google",
            json={"id_token": "bad-token", "timezone": "America/New_York"},
        )

    assert response.status_code == 401
    assert "detail" in response.json()
    assert db_session.scalar(select(func.count()).select_from(User)) == 0


def test_post_auth_google_invalid_timezone_returns_422(
    client: TestClient,
    db_session: Session,
) -> None:
    response = client.post(
        "/auth/google",
        json={"id_token": "valid-token", "timezone": "Not/A_Timezone"},
    )

    assert response.status_code == 422
    assert "detail" in response.json()
    assert db_session.scalar(select(func.count()).select_from(User)) == 0


def test_post_auth_google_blank_timezone_returns_422(
    client: TestClient,
    db_session: Session,
) -> None:
    response = client.post(
        "/auth/google",
        json={"id_token": "valid-token", "timezone": "   "},
    )

    assert response.status_code == 422
    assert "detail" in response.json()
    assert db_session.scalar(select(func.count()).select_from(User)) == 0


def test_post_auth_google_returning_user_does_not_duplicate(
    client: TestClient,
    db_session: Session,
) -> None:
    first_claims = {
        "email": "alex@example.com",
        "email_verified": True,
        "name": "Alex",
    }
    second_claims = {
        "email": "ALEX@example.com",
        "email_verified": True,
        "name": "Alex",
    }

    with patch(
        "app.services.auth_service.google_id_token.verify_oauth2_token",
        return_value=first_claims,
    ):
        first_res = client.post(
            "/auth/google",
            json={"id_token": "token-1", "timezone": "America/New_York"},
        )

    with patch(
        "app.services.auth_service.google_id_token.verify_oauth2_token",
        return_value=second_claims,
    ):
        second_res = client.post(
            "/auth/google",
            json={"id_token": "token-2", "timezone": "Europe/London"},
        )

    assert first_res.status_code == 200
    assert second_res.status_code == 200
    assert second_res.json()["user"]["id"] == first_res.json()["user"]["id"]
    assert second_res.json()["user"]["timezone"] == "America/New_York"
    assert db_session.scalar(select(func.count()).select_from(User)) == 1


def _sign_in(client: TestClient, email: str, name: str, timezone: str = "UTC") -> dict:
    claims = {"email": email, "email_verified": True, "name": name}
    with patch(
        "app.services.auth_service.google_id_token.verify_oauth2_token",
        return_value=claims,
    ):
        response = client.post(
            "/auth/google",
            json={"id_token": f"token-{email}", "timezone": timezone},
        )
    assert response.status_code == 200
    return response.json()


def test_get_me_returns_authenticated_user_profile(client: TestClient) -> None:
    auth_data = _sign_in(client, "alex@example.com", "Alex", "America/New_York")

    response = client.get(
        "/me",
        headers={"Authorization": f"Bearer {auth_data['access_token']}"},
    )

    assert response.status_code == 200
    assert response.json() == auth_data["user"]


def test_get_me_missing_or_malformed_token_returns_401(client: TestClient) -> None:
    assert client.get("/me").status_code == 401
    assert client.get("/me", headers={"Authorization": "Basic abc"}).status_code == 401
    assert client.get("/me", headers={"Authorization": "Bearer not-a-jwt"}).status_code == 401


def test_get_me_expired_token_returns_401(client: TestClient) -> None:
    auth_data = _sign_in(client, "alex@example.com", "Alex")
    expired_time = datetime.now(UTC) - timedelta(days=31)
    expired_token = jwt.encode(
        {
            "sub": str(auth_data["user"]["id"]),
            "iat": expired_time - timedelta(days=1),
            "exp": expired_time,
        },
        TEST_JWT_SECRET,
        algorithm=ALGORITHM,
    )

    response = client.get(
        "/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )

    assert response.status_code == 401
    assert "detail" in response.json()


def test_get_me_unknown_user_returns_401(client: TestClient) -> None:
    now = datetime.now(UTC)
    token = jwt.encode(
        {"sub": "999999", "iat": now, "exp": now + timedelta(days=30)},
        TEST_JWT_SECRET,
        algorithm=ALGORITHM,
    )

    response = client.get("/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401


def test_get_me_enforces_user_isolation(client: TestClient) -> None:
    user_a = _sign_in(client, "alice@example.com", "Alice", "America/New_York")
    user_b = _sign_in(client, "bob@example.com", "Bob", "Europe/London")

    res_a = client.get(
        "/me",
        headers={"Authorization": f"Bearer {user_a['access_token']}"},
    )
    res_b = client.get(
        "/me",
        headers={"Authorization": f"Bearer {user_b['access_token']}"},
    )

    assert res_a.status_code == 200
    assert res_b.status_code == 200
    assert res_a.json()["email"] == "alice@example.com"
    assert res_a.json()["id"] != res_b.json()["id"]
    assert res_b.json()["email"] == "bob@example.com"
