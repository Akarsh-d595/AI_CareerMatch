from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class SkillOut(BaseModel):
    id: int
    skill_name: str
    canonical_name: str
    category: str
    proficiency: Optional[str] = None
    source: str
    is_verified: bool
    confidence: float

    model_config = {"from_attributes": True}


class SkillCorrectionRequest(BaseModel):
    skills: list[str] = Field(default_factory=list)


class SkillDictionaryCreate(BaseModel):
    canonical_name: str = Field(min_length=1, max_length=128)
    category: str = Field(min_length=2, max_length=128)
    synonyms: list[str] = Field(default_factory=list)
    description: Optional[str] = None


class SkillDictionaryUpdate(BaseModel):
    canonical_name: Optional[str] = Field(default=None, min_length=1, max_length=128)
    category: Optional[str] = Field(default=None, min_length=2, max_length=128)
    synonyms: Optional[list[str]] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class SkillDictionaryOut(BaseModel):
    id: int
    canonical_name: str
    category: str
    synonyms_json: list[str]
    description: Optional[str] = None
    is_active: bool

    model_config = {"from_attributes": True}


class ResumeOut(BaseModel):
    id: int
    candidate_id: int
    original_filename: str
    file_type: str
    file_size_bytes: int
    extraction_method: Optional[str] = None
    parse_status: str
    parse_error: Optional[str] = None
    is_primary: bool
    sections_json: dict[str, Any] = Field(default_factory=dict)
    regex_entities_json: dict[str, Any] = Field(default_factory=dict)
    nlp_entities_json: dict[str, Any] = Field(default_factory=dict)
    raw_text: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class BulkUploadResultItem(BaseModel):
    filename: str
    status: str
    resume_id: Optional[int] = None
    candidate_id: Optional[int] = None
    error: Optional[str] = None
