from typing import Optional

from pydantic import BaseModel, Field


class AnalyzeMatchRequest(BaseModel):
    candidate_id: int
    job_description_id: Optional[int] = None
    job_listing_id: Optional[int] = None
    custom_weights: Optional[dict[str, float]] = None


class MatchBreakdownOut(BaseModel):
    candidate_id: int
    candidate_name: Optional[str] = None
    candidate_headline: Optional[str] = None
    candidate_experience_years: Optional[float] = None
    candidate_stage: Optional[str] = None
    job_description_id: Optional[int] = None
    job_listing_id: Optional[int] = None
    overall_score: float
    required_skill_score: float
    preferred_skill_score: float
    semantic_score: float
    experience_score: float
    education_score: float
    location_score: float
    category: str
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    preferred_matched: list[str] = Field(default_factory=list)
    explanation: str
    weights_used: dict[str, float] = Field(default_factory=dict)
    notice: str = (
        "Compatibility scores measure profile alignment with stated requirements. "
        "They do not represent hiring probability and do not auto-reject candidates."
    )
