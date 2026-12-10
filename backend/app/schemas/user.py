from datetime import datetime, time

from pydantic import BaseModel, ConfigDict


class UserResponse(BaseModel):
    """Public profile representation of a Sip user."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    daily_goal_ml: int
    timezone: str
    reminder_enabled: bool
    reminder_start: time
    reminder_end: time
    reminder_interval_min: int
    created_at: datetime
