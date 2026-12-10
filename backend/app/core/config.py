import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel

_ENV_PATH = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseModel):
    """Application settings loaded from environment variables."""

    database_url: str
    google_client_id: str
    jwt_secret: str


def get_settings() -> Settings:
    """Load required settings from backend/.env and environment variables."""
    load_dotenv(_ENV_PATH)
    database_url = os.environ.get("DATABASE_URL", "")
    google_client_id = os.environ.get("GOOGLE_CLIENT_ID", "")
    jwt_secret = os.environ.get("JWT_SECRET", "")

    missing = [
        name
        for name, value in (
            ("DATABASE_URL", database_url),
            ("GOOGLE_CLIENT_ID", google_client_id),
            ("JWT_SECRET", jwt_secret),
        )
        if not value
    ]
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")

    return Settings(
        database_url=database_url,
        google_client_id=google_client_id,
        jwt_secret=jwt_secret,
    )
