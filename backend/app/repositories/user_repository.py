from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


class UserRepository:
    """Data access layer for User records."""

    def __init__(self, db: Session) -> None:
        self._db = db

    @staticmethod
    def _normalize_email(email: str) -> str:
        return email.strip().lower()

    def get_by_email(self, email: str) -> User | None:
        """Find a user by normalized lowercase email."""
        normalized = self._normalize_email(email)
        stmt = select(User).where(User.email == normalized)
        return self._db.scalar(stmt)

    def get_by_id(self, user_id: int) -> User | None:
        """Find a user by primary key ID."""
        stmt = select(User).where(User.id == user_id)
        return self._db.scalar(stmt)

    def create(self, *, name: str, email: str, timezone: str) -> User:
        """Create and persist a new user with default hydration and reminder settings."""
        user = User(
            name=name,
            email=self._normalize_email(email),
            timezone=timezone,
        )
        self._db.add(user)
        self._db.commit()
        self._db.refresh(user)
        return user
