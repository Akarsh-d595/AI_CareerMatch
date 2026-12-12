from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class AutomationRunOut(BaseModel):
    id: int
    job_name: str
    status: str
    started_at: datetime
    finished_at: Optional[datetime] = None
    next_run_at: Optional[datetime] = None
    items_processed: int
    items_created: int
    details_json: dict[str, Any] = Field(default_factory=dict)
    error_message: Optional[str] = None

    model_config = {"from_attributes": True}


class JobSourceOut(BaseModel):
    id: int
    name: str
    provider_type: str
    base_url: Optional[str] = None
    is_enabled: bool
    is_demo: bool
    config_json: dict[str, Any] = Field(default_factory=dict)
    last_synced_at: Optional[datetime] = None
    last_status: Optional[str] = None

    model_config = {"from_attributes": True}


class JobSourceUpdate(BaseModel):
    is_enabled: Optional[bool] = None
    config_json: Optional[dict[str, Any]] = None
