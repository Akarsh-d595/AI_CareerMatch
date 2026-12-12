from datetime import datetime, timedelta, timezone

from app.db.seed import DEMO_JOBS
from app.services.job_discovery.base import JobSourceAdapter, NormalizedJob


class DemoJobProvider(JobSourceAdapter):
    """Demo job provider returning clearly labeled sample job listings."""

    provider_type = "demo"

    def fetch_jobs(self, config: dict) -> list[NormalizedJob]:
        now = datetime.now(timezone.utc)
        results: list[NormalizedJob] = []
        for idx, item in enumerate(DEMO_JOBS):
            results.append(
                NormalizedJob(
                    external_id=item["external_id"],
                    title=item["title"],
                    company=item["company"],
                    description=item["description"],
                    required_skills=item["required_skills"],
                    preferred_skills=item["preferred_skills"],
                    min_experience_years=item["min_experience_years"],
                    experience_text=item["experience_text"],
                    education_requirement=item["education_requirement"],
                    location=item["location"],
                    work_mode=item["work_mode"],
                    salary_min=item["salary_min"],
                    salary_max=item["salary_max"],
                    salary_currency=item["salary_currency"],
                    salary_text=item["salary_text"],
                    employment_type=item["employment_type"],
                    posted_at=now - timedelta(days=idx + 1),
                    expires_at=now + timedelta(days=30),
                    application_url=item["application_url"],
                    is_sample=True,
                )
            )
        return results
