from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

from app.schemas.resume import ResumeOut, SkillOut


HiringStage = Literal["new", "reviewing", "shortlisted", "interview", "offer", "rejected", "hired"]


class EducationOut(BaseModel):
    id: int
    institution: str
    degree: Optional[str] = None
    field_of_study: Optional[str] = None
    start_year: Optional[str] = None
    end_year: Optional[str] = None
    gpa: Optional[str] = None
    is_current: bool

    model_config = {"from_attributes": True}


class WorkExperienceOut(BaseModel):
    id: int
    job_title: str
    company_name: str
    location: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    is_current: bool
    duration_months: Optional[int] = None
    description: Optional[str] = None

    model_config = {"from_attributes": True}


class ProjectOut(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    technologies_json: list[str] = Field(default_factory=list)
    url: Optional[str] = None

    model_config = {"from_attributes": True}


class CertificationOut(BaseModel):
    id: int
    name: str
    issuer: Optional[str] = None
    issue_date: Optional[str] = None
    expiry_date: Optional[str] = None
    credential_url: Optional[str] = None

    model_config = {"from_attributes": True}


class CandidateSummaryOut(BaseModel):
    id: int
    user_id: Optional[int] = None
    full_name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    preferred_work_mode: str
    headline: Optional[str] = None
    total_experience_years: Optional[float] = None
    hiring_stage: str
    skills: list[SkillOut] = Field(default_factory=list)
    education: list[EducationOut] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CandidateDetailOut(CandidateSummaryOut):
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    summary: Optional[str] = None
    experience_evidence: Optional[str] = None
    recruiter_notes: Optional[str] = None
    achievements_json: list[str] = Field(default_factory=list)
    uncertain_fields_json: list[str] = Field(default_factory=list)
    work_experience: list[WorkExperienceOut] = Field(default_factory=list)
    projects: list[ProjectOut] = Field(default_factory=list)
    certifications: list[CertificationOut] = Field(default_factory=list)
    resumes: list[ResumeOut] = Field(default_factory=list)


class CandidateUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    email: Optional[str] = Field(default=None, max_length=255)
    phone: Optional[str] = Field(default=None, max_length=64)
    location: Optional[str] = Field(default=None, max_length=255)
    preferred_work_mode: Optional[Literal["any", "remote", "hybrid", "onsite"]] = None
    linkedin_url: Optional[str] = Field(default=None, max_length=512)
    github_url: Optional[str] = Field(default=None, max_length=512)
    portfolio_url: Optional[str] = Field(default=None, max_length=512)
    headline: Optional[str] = Field(default=None, max_length=255)
    summary: Optional[str] = None
    total_experience_years: Optional[float] = Field(default=None, ge=0, le=60)
    recruiter_notes: Optional[str] = None


class StageUpdateRequest(BaseModel):
    hiring_stage: HiringStage
    notes: Optional[str] = None


class CandidateCompareRequest(BaseModel):
    candidate_ids: list[int] = Field(min_length=2, max_length=6)
    job_description_id: Optional[int] = None
