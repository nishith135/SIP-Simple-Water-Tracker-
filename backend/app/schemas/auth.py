from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, field_validator

from app.schemas.user import UserResponse


class GoogleAuthRequest(BaseModel):
    """Request payload for Google ID token sign-in."""

    id_token: str
    timezone: str

    @field_validator("id_token")
    @classmethod
    def validate_id_token(cls, value: str) -> str:
        """Ensure id_token is a non-empty string."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("id_token must not be empty")
        return cleaned

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        """Ensure timezone is a non-empty valid IANA timezone identifier."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Invalid IANA timezone")
        try:
            ZoneInfo(cleaned)
        except (ZoneInfoNotFoundError, KeyError, ValueError) as exc:
            raise ValueError("Invalid IANA timezone") from exc
        return cleaned


class TokenResponse(BaseModel):
    """Response payload containing a 30-day bearer token and user profile."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse
