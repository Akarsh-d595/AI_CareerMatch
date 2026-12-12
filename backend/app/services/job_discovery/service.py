from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.db.models import AutomationRun, CandidateProfile, JobListing, JobSource
from app.services.job_discovery.base import (
    JobSourceAdapter,
    NormalizedJob,
    compute_job_dedup_hash,
)
from app.services.job_discovery.demo_provider import DemoJobProvider
from app.services.job_discovery.providers import (
    AdzunaJobProvider,
    ArbeitnowJobProvider,
    GreenhouseJobProvider,
    LeverJobProvider,
    RemotiveJobProvider,
)
from app.services.matching_engine import refresh_recommendations_for_candidate
from app.services.skill_extractor import extract_skills_from_text, normalize_skill_list

logger = get_logger("job_discovery.service")

ADAPTER_REGISTRY: dict[str, JobSourceAdapter] = {
    "demo": DemoJobProvider(),
    "remotive": RemotiveJobProvider(),
    "arbeitnow": ArbeitnowJobProvider(),
    "adzuna": AdzunaJobProvider(),
    "greenhouse": GreenhouseJobProvider(),
    "lever": LeverJobProvider(),
}


def upsert_normalized_jobs(
    db: Session,
    source: JobSource,
    items: list[NormalizedJob],
) -> tuple[int, int]:
    """Normalize, extract skills if missing, deduplicate, and store job listings."""
    now = datetime.now(timezone.utc)
    processed = 0
    created = 0
    seen_in_batch: dict[str, JobListing] = {}

    for item in items:
        processed += 1
        d_hash = compute_job_dedup_hash(item.company, item.title, item.location)

        existing = seen_in_batch.get(d_hash)
        if not existing and item.external_id:
            existing = (
                db.query(JobListing)
                .filter(
                    JobListing.source_id == source.id,
                    JobListing.external_id == item.external_id,
                )
                .first()
            )
        if not existing:
            existing = db.query(JobListing).filter(JobListing.dedup_hash == d_hash).first()

        req_skills = normalize_skill_list(db, item.required_skills)
        if not req_skills and item.description:
            req_skills = [s.canonical_name for s in extract_skills_from_text(db, item.description)][:8]
        pref_skills = normalize_skill_list(db, item.preferred_skills)

        if existing:
            existing.last_verified_at = now
            existing.is_expired = False
            if item.description:
                existing.description = item.description
            if req_skills:
                existing.required_skills_json = req_skills
            if pref_skills:
                existing.preferred_skills_json = pref_skills
            existing.salary_min = item.salary_min
            existing.salary_max = item.salary_max
            existing.salary_text = item.salary_text
        else:
            new_listing = JobListing(
                source_id=source.id,
                external_id=item.external_id,
                dedup_hash=d_hash,
                title=item.title,
                company=item.company,
                description=item.description,
                required_skills_json=req_skills,
                preferred_skills_json=pref_skills,
                min_experience_years=item.min_experience_years,
                experience_text=item.experience_text,
                education_requirement=item.education_requirement,
                location=item.location,
                work_mode=item.work_mode,
                salary_min=item.salary_min,
                salary_max=item.salary_max,
                salary_currency=item.salary_currency,
                salary_text=item.salary_text,
                employment_type=item.employment_type,
                posted_at=item.posted_at or now,
                expires_at=item.expires_at,
                application_url=item.application_url or "https://example.com/apply",
                source_name=source.name,
                is_sample=item.is_sample,
                is_expired=False,
                last_verified_at=now,
            )
            db.add(new_listing)
            seen_in_batch[d_hash] = new_listing
            created += 1

    db.flush()
    return processed, created


def mark_expired_listings(db: Session) -> int:
    now = datetime.now(timezone.utc)
    expired = (
        db.query(JobListing)
        .filter(
            JobListing.is_expired == False,  # noqa: E712
            JobListing.expires_at.isnot(None),
            JobListing.expires_at < now,
        )
        .all()
    )
    for row in expired:
        row.is_expired = True
    db.flush()
    return len(expired)


def run_job_discovery(db: Session) -> AutomationRun:
    """Execute job discovery across all enabled JobSources and refresh job seeker recommendations."""
    now = datetime.now(timezone.utc)
    run = AutomationRun(job_name="job_discovery", status="running", started_at=now)
    db.add(run)
    db.commit()
    db.refresh(run)

    total_processed = 0
    total_created = 0
    source_results: dict[str, str] = {}
    errors: list[str] = []

    try:
        sources = db.query(JobSource).filter(JobSource.is_enabled == True).all()  # noqa: E712
        for src in sources:
            adapter = ADAPTER_REGISTRY.get(src.provider_type)
            if not adapter:
                source_results[src.name] = f"Unsupported provider_type '{src.provider_type}'"
                continue
            try:
                items = adapter.fetch_jobs(src.config_json or {})
                proc, created = upsert_normalized_jobs(db, src, items)
                total_processed += proc
                total_created += created
                src.last_synced_at = datetime.now(timezone.utc)
                src.last_status = f"Synced {proc} items ({created} new)"
                source_results[src.name] = src.last_status
            except Exception as exc:
                msg = f"{src.name}: {exc}"
                errors.append(msg)
                src.last_status = f"Error: {exc}"
                source_results[src.name] = src.last_status

        expired_count = mark_expired_listings(db)

        # Refresh matches for registered job seekers
        seekers = db.query(CandidateProfile).filter(CandidateProfile.user_id.isnot(None)).all()
        for cand in seekers:
            refresh_recommendations_for_candidate(db, cand)

        run.status = "success" if not errors else "partial_error"
        run.finished_at = datetime.now(timezone.utc)
        run.items_processed = total_processed
        run.items_created = total_created
        run.details_json = {
            "sources": source_results,
            "expired_marked": expired_count,
            "seekers_refreshed": len(seekers),
        }
        run.error_message = "; ".join(errors) if errors else None
        db.commit()
        db.refresh(run)
        return run
    except Exception as exc:
        run.status = "failed"
        run.finished_at = datetime.now(timezone.utc)
        run.error_message = str(exc)
        db.commit()
        db.refresh(run)
        return run
