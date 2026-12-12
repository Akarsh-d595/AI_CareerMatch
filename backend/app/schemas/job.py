from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class JobDescriptionWeights(BaseModel):
    required_skills: float = Field(default=40.0, ge=0, le=100)
    preferred_skills: float = Field(default=20.0, ge=0, le=100)
    semantic_similarity: float = Field(default=15.0, ge=0, le=100)
    experience: float = Field(default=15.0, ge=0, le=100)
    education: float = Field(default=10.0, ge=0, le=100)


class JobDescriptionCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    company_name: str = Field(default="", max_length=255)
    description: str = Field(min_length=10)
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    min_experience_years: float = Field(default=0.0, ge=0, le=50)
    education_requirement: Optional[str] = Field(default=None, max_length=255)
    location: Optional[str] = Field(default=None, max_length=255)
    work_mode: Literal["remote", "hybrid", "onsite"] = "hybrid"
    salary_min: Optional[float] = Field(default=None, ge=0)
    salary_max: Optional[float] = Field(default=None, ge=0)
    salary_currency: str = Field(default="USD", max_length=16)
    weights: Optional[JobDescriptionWeights] = None


class JobDescriptionUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=255)
    company_name: Optional[str] = Field(default=None, max_length=255)
    description: Optional[str] = Field(default=None, min_length=10)
    required_skills: Optional[list[str]] = None
    preferred_skills: Optional[list[str]] = None
    min_experience_years: Optional[float] = Field(default=None, ge=0, le=50)
    education_requirement: Optional[str] = Field(default=None, max_length=255)
    location: Optional[str] = Field(default=None, max_length=255)
    work_mode: Optional[Literal["remote", "hybrid", "onsite"]] = None
    salary_min: Optional[float] = Field(default=None, ge=0)
    salary_max: Optional[float] = Field(default=None, ge=0)
    salary_currency: Optional[str] = Field(default=None, max_length=16)
    weights: Optional[JobDescriptionWeights] = None
    status: Optional[Literal["open", "paused", "closed"]] = None


class JobDescriptionOut(BaseModel):
    id: int
    recruiter_id: int
    title: str
    company_name: str
    description: str
    required_skills_json: list[str]
    preferred_skills_json: list[str]
    min_experience_years: float
    education_requirement: Optional[str] = None
    location: Optional[str] = None
    work_mode: str
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_currency: str
    weights_json: dict
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class JobListingOut(BaseModel):
    id: int
    source_id: int
    external_id: Optional[str] = None
    title: str
    company: str
    description: str
    required_skills_json: list[str]
    preferred_skills_json: list[str]
    min_experience_years: Optional[float] = None
    experience_text: Optional[str] = None
    education_requirement: Optional[str] = None
    location: str
    work_mode: str
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_currency: Optional[str] = None
    salary_text: Optional[str] = None
    employment_type: str
    posted_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    application_url: str
    source_name: str
    is_sample: bool
    is_expired: bool
    last_verified_at: datetime

    model_config = {"from_attributes": True}


class JobRecommendationOut(BaseModel):
    job: JobListingOut
    overall_score: float
    required_skill_score: float
    preferred_skill_score: float
    semantic_score: float
    experience_score: float
    education_score: float
    location_score: float
    category: str
    matched_skills: list[str]
    missing_skills: list[str]
    preferred_matched: list[str]
    explanation: str
    is_saved: bool = False
    is_applied: bool = False
    is_hidden: bool = False


class SaveJobRequest(BaseModel):
    notes: Optional[str] = None
    reminder_at: Optional[datetime] = None


class JobFeedbackRequest(BaseModel):
    feedback_type: Literal["relevant", "not_relevant", "saved", "applied", "hidden"]
    reason: Optional[str] = None
