from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
import hashlib
from typing import Optional


@dataclass
class NormalizedJob:
    external_id: str
    title: str
    company: str
    description: str
    required_skills: list[str] = field(default_factory=list)
    preferred_skills: list[str] = field(default_factory=list)
    min_experience_years: Optional[float] = None
    experience_text: Optional[str] = None
    education_requirement: Optional[str] = None
    location: str = "Not specified"
    work_mode: str = "Not specified"
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_currency: Optional[str] = None
    salary_text: Optional[str] = None
    employment_type: str = "Full-time"
    posted_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    application_url: str = ""
    is_sample: bool = False


def compute_job_dedup_hash(company: str, title: str, location: str) -> str:
    """Create deterministic normalized hash for cross-source deduplication."""
    norm = f"{company.strip().lower()}|{title.strip().lower()}|{location.strip().lower()}"
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()


def normalize_work_mode(text: Optional[str]) -> str:
    low = (text or "").lower()
    if "remote" in low:
        return "remote"
    if "hybrid" in low:
        return "hybrid"
    if "on-site" in low or "onsite" in low or "in-person" in low:
        return "onsite"
    return "Not specified"


class JobSourceAdapter(ABC):
    """Common adapter interface for authorized/official job providers."""

    provider_type: str

    @abstractmethod
    def fetch_jobs(self, config: dict) -> list[NormalizedJob]:
        """Retrieve and normalize job listings from the provider."""
