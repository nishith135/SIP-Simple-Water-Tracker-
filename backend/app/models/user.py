from datetime import UTC, datetime, time

from sqlalchemy import Boolean, DateTime, Integer, String, Time, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class User(Base):
    """Registered Sip user account."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    daily_goal_ml: Mapped[int] = mapped_column(
        Integer, nullable=False, default=2500, server_default=text("2500")
    )
    timezone: Mapped[str] = mapped_column(String(64), nullable=False)
    reminder_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    reminder_start: Mapped[time] = mapped_column(
        Time, nullable=False, default=time(8, 0, 0), server_default=text("'08:00:00'")
    )
    reminder_end: Mapped[time] = mapped_column(
        Time, nullable=False, default=time(22, 0, 0), server_default=text("'22:00:00'")
    )
    reminder_interval_min: Mapped[int] = mapped_column(
        Integer, nullable=False, default=120, server_default=text("120")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )
