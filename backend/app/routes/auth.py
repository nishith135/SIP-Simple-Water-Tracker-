from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.repositories.user_repository import UserRepository
from app.schemas.auth import GoogleAuthRequest, TokenResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


def get_auth_service(
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AuthService:
    """Build AuthService with request-scoped repository and settings."""
    return AuthService(user_repo=UserRepository(db), settings=settings)


@router.post("/google", response_model=TokenResponse)
def google_sign_in(
    payload: GoogleAuthRequest,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> TokenResponse:
    """Authenticate a user with a Google ID token and device timezone."""
    return auth_service.authenticate_google_user(
        id_token=payload.id_token,
        timezone=payload.timezone,
    )
