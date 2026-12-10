from typing import Any

from fastapi import HTTPException, status
from google.auth.exceptions import GoogleAuthError
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token

from app.core.config import Settings
from app.core.security import create_access_token
from app.repositories.user_repository import UserRepository
from app.schemas.auth import TokenResponse
from app.schemas.user import UserResponse


class AuthService:
    """Handles Google ID token verification and user sign-in."""

    def __init__(self, user_repo: UserRepository, settings: Settings) -> None:
        self._user_repo = user_repo
        self._settings = settings

    def verify_google_token(self, id_token: str) -> dict[str, Any]:
        """Verify a Google ID token and return its claims if email is verified."""
        try:
            claims: dict[str, Any] = google_id_token.verify_oauth2_token(
                id_token,
                google_requests.Request(),
                self._settings.google_client_id,
            )
        except (ValueError, GoogleAuthError) as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired Google token",
            ) from exc

        email = claims.get("email")
        email_verified = claims.get("email_verified")
        if not email_verified or not isinstance(email, str) or not email.strip():
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Google account email is not verified",
            )

        return claims

    def authenticate_google_user(self, id_token: str, timezone: str) -> TokenResponse:
        """Sign in a user via Google ID token, creating their account on first sign-in."""
        claims = self.verify_google_token(id_token)
        email = str(claims["email"]).strip().lower()
        raw_name = claims.get("name")
        name = (
            raw_name.strip()
            if isinstance(raw_name, str) and raw_name.strip()
            else email.split("@", 1)[0]
        )

        user = self._user_repo.get_by_email(email)
        if user is None:
            user = self._user_repo.create(name=name, email=email, timezone=timezone)

        access_token = create_access_token(user.id, self._settings.jwt_secret)
        return TokenResponse(
            access_token=access_token,
            user=UserResponse.model_validate(user),
        )
