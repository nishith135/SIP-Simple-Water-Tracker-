from datetime import time
from unittest.mock import patch

import pytest
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import decode_access_token
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService


def test_first_time_google_sign_in_creates_user_with_defaults(
    user_repo: UserRepository,
    test_settings: Settings,
) -> None:
    service = AuthService(user_repo=user_repo, settings=test_settings)
    claims = {
        "email": "alex@example.com",
        "email_verified": True,
        "name": "Alex",
    }

    with patch(
        "app.services.auth_service.google_id_token.verify_oauth2_token",
        return_value=claims,
    ):
        result = service.authenticate_google_user(
            id_token="valid-google-token",
            timezone="America/New_York",
        )

    assert result.token_type == "bearer"
    assert decode_access_token(result.access_token, test_settings.jwt_secret) == result.user.id
    assert result.user.name == "Alex"
    assert result.user.email == "alex@example.com"
    assert result.user.daily_goal_ml == 2500
    assert result.user.timezone == "America/New_York"
    assert result.user.reminder_enabled is False
    assert result.user.reminder_start == time(8, 0, 0)
    assert result.user.reminder_end == time(22, 0, 0)
    assert result.user.reminder_interval_min == 120


def test_missing_google_name_falls_back_to_email_local_part(
    user_repo: UserRepository,
    test_settings: Settings,
) -> None:
    service = AuthService(user_repo=user_repo, settings=test_settings)
    claims = {
        "email": "taylor@example.com",
        "email_verified": True,
        "name": "   ",
    }

    with patch(
        "app.services.auth_service.google_id_token.verify_oauth2_token",
        return_value=claims,
    ):
        result = service.authenticate_google_user(
            id_token="valid-google-token",
            timezone="UTC",
        )

    assert result.user.name == "taylor"


def test_invalid_google_token_raises_401_without_creating_user(
    db_session: Session,
    user_repo: UserRepository,
    test_settings: Settings,
) -> None:
    service = AuthService(user_repo=user_repo, settings=test_settings)

    with patch(
        "app.services.auth_service.google_id_token.verify_oauth2_token",
        side_effect=ValueError("Token expired"),
    ):
        with pytest.raises(HTTPException) as exc_info:
            service.authenticate_google_user(
                id_token="expired-token",
                timezone="UTC",
            )

    assert exc_info.value.status_code == 401
    count = db_session.scalar(select(func.count()).select_from(User))
    assert count == 0


def test_unverified_google_email_raises_401(
    db_session: Session,
    user_repo: UserRepository,
    test_settings: Settings,
) -> None:
    service = AuthService(user_repo=user_repo, settings=test_settings)
    claims = {
        "email": "unverified@example.com",
        "email_verified": False,
        "name": "Unverified",
    }

    with patch(
        "app.services.auth_service.google_id_token.verify_oauth2_token",
        return_value=claims,
    ):
        with pytest.raises(HTTPException) as exc_info:
            service.authenticate_google_user(
                id_token="unverified-token",
                timezone="UTC",
            )

    assert exc_info.value.status_code == 401
    count = db_session.scalar(select(func.count()).select_from(User))
    assert count == 0


def test_returning_user_reuses_existing_account_and_preserves_settings(
    db_session: Session,
    user_repo: UserRepository,
    test_settings: Settings,
) -> None:
    service = AuthService(user_repo=user_repo, settings=test_settings)
    first_claims = {
        "email": "alex@example.com",
        "email_verified": True,
        "name": "Alex",
    }
    returning_claims = {
        "email": "Alex@Example.com",
        "email_verified": True,
        "name": "Alex Updated",
    }

    with patch(
        "app.services.auth_service.google_id_token.verify_oauth2_token",
        return_value=first_claims,
    ):
        first = service.authenticate_google_user(
            id_token="token-1",
            timezone="America/New_York",
        )

    existing = db_session.get(User, first.user.id)
    assert existing is not None
    existing.daily_goal_ml = 3000
    db_session.commit()

    with patch(
        "app.services.auth_service.google_id_token.verify_oauth2_token",
        return_value=returning_claims,
    ):
        second = service.authenticate_google_user(
            id_token="token-2",
            timezone="Asia/Kolkata",
        )

    count = db_session.scalar(select(func.count()).select_from(User))
    assert count == 1
    assert second.user.id == first.user.id
    assert second.user.timezone == "America/New_York"
    assert second.user.daily_goal_ml == 3000
