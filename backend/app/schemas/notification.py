from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class NotificationOut(BaseModel):
    id: int
    user_id: int
    title: str
    message: str
    notification_type: str
    job_listing_id: Optional[int] = None
    match_score: Optional[float] = None
    application_url: Optional[str] = None
    is_read: bool
    email_sent: bool
    email_status: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationPreferenceOut(BaseModel):
    alerts_enabled: bool
    email_enabled: bool
    frequency: str
    min_match_score: float
    reminders_enabled: bool
    unsubscribe_token: str
    last_digest_sent_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class NotificationPreferenceUpdate(BaseModel):
    alerts_enabled: Optional[bool] = None
    email_enabled: Optional[bool] = None
    frequency: Optional[Literal["daily", "weekly"]] = None
    min_match_score: Optional[float] = Field(default=None, ge=0, le=100)
    reminders_enabled: Optional[bool] = None
