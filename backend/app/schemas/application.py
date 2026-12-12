from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


ApplicationStatus = Literal[
    "Saved",
    "Interested",
    "Applied",
    "Interview",
    "Offer",
    "Rejected",
    "Withdrawn",
]


class ApplicationCreate(BaseModel):
    job_listing_id: Optional[int] = None
    job_title: Optional[str] = Field(default=None, max_length=255)
    company: Optional[str] = Field(default=None, max_length=255)
    application_url: Optional[str] = Field(default=None, max_length=1024)
    status: ApplicationStatus = "Applied"
    notes: Optional[str] = None


class ApplicationUpdate(BaseModel):
    status: Optional[ApplicationStatus] = None
    notes: Optional[str] = None


class ApplicationOut(BaseModel):
    id: int
    user_id: int
    candidate_id: int
    job_listing_id: Optional[int] = None
    job_title: str
    company: str
    application_url: Optional[str] = None
    status: str
    applied_at: Optional[datetime] = None
    notes: Optional[str] = None
    timeline_json: list[dict]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
