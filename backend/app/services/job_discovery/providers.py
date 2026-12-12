from datetime import datetime, timedelta, timezone
import html
import re

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger
from app.services.job_discovery.base import JobSourceAdapter, NormalizedJob, normalize_work_mode

logger = get_logger("job_discovery.providers")


def _strip_html(raw: str) -> str:
    clean = re.sub(r"<[^>]+>", " ", raw or "")
    clean = html.unescape(clean)
    return re.sub(r"\s+", " ", clean).strip()


def _extract_min_exp_from_text(text: str) -> tuple[float | None, str | None]:
    m = re.search(r"\b(\d{1,2})\s*\+?\s*(?:years?|yrs?)\b", text or "", re.IGNORECASE)
    if m:
        yrs = float(m.group(1))
        if 0 < yrs <= 20:
            return yrs, m.group(0)
    return None, None


class RemotiveJobProvider(JobSourceAdapter):
    """Official Remotive public remote-jobs API adapter."""

    provider_type = "remotive"

    def fetch_jobs(self, config: dict) -> list[NormalizedJob]:
        category = config.get("category", "software-dev")
        limit = int(config.get("limit", 20))
        url = "https://remotive.com/api/remote-jobs"
        resp = httpx.get(url, params={"category": category, "limit": limit}, timeout=15.0)
        resp.raise_for_status()
        payload = resp.json()
        now = datetime.now(timezone.utc)
        jobs: list[NormalizedJob] = []
        for item in payload.get("jobs", [])[:limit]:
            desc = _strip_html(item.get("description", ""))
            salary_raw = (item.get("salary") or "").strip() or None
            min_exp, exp_txt = _extract_min_exp_from_text(desc)
            posted = None
            if item.get("publication_date"):
                try:
                    posted = datetime.fromisoformat(item["publication_date"].replace("Z", "+00:00"))
                except Exception:
                    posted = now
            jobs.append(
                NormalizedJob(
                    external_id=str(item.get("id", "")),
                    title=item.get("title", "Untitled Role"),
                    company=item.get("company_name", "Unknown Company"),
                    description=desc[:4000],
                    required_skills=item.get("tags") or [],
                    preferred_skills=[],
                    min_experience_years=min_exp,
                    experience_text=exp_txt,
                    location=item.get("candidate_required_location") or "Remote",
                    work_mode="remote",
                    salary_text=salary_raw,
                    employment_type=item.get("job_type") or "Full-time",
                    posted_at=posted,
                    expires_at=now + timedelta(days=30),
                    application_url=item.get("url") or "",
                    is_sample=False,
                )
            )
        return jobs


class ArbeitnowJobProvider(JobSourceAdapter):
    """Official Arbeitnow public job-board JSON API adapter (no key required)."""

    provider_type = "arbeitnow"

    def fetch_jobs(self, config: dict) -> list[NormalizedJob]:
        limit = int(config.get("limit", 25))
        url = "https://www.arbeitnow.com/api/job-board-api"
        resp = httpx.get(url, timeout=15.0, follow_redirects=True)
        resp.raise_for_status()
        payload = resp.json()
        now = datetime.now(timezone.utc)
        jobs: list[NormalizedJob] = []
        for item in payload.get("data", [])[:limit]:
            desc = _strip_html(item.get("description", ""))
            min_exp, exp_txt = _extract_min_exp_from_text(desc)
            posted = now
            if item.get("created_at"):
                try:
                    posted = datetime.fromtimestamp(int(item["created_at"]), tz=timezone.utc)
                except Exception:
                    posted = now
            is_remote = bool(item.get("remote"))
            loc = (item.get("location") or "").strip() or ("Remote" if is_remote else "Not specified")
            work_mode = "remote" if is_remote else normalize_work_mode(f"{loc} {desc}")
            job_types = item.get("job_types") or []
            jobs.append(
                NormalizedJob(
                    external_id=str(item.get("slug", "")),
                    title=item.get("title", "Untitled Role"),
                    company=item.get("company_name", "Unknown Company"),
                    description=desc[:4000],
                    required_skills=item.get("tags") or [],
                    preferred_skills=[],
                    min_experience_years=min_exp,
                    experience_text=exp_txt,
                    location=loc,
                    work_mode=work_mode,
                    employment_type=job_types[0] if job_types else "Full-time",
                    posted_at=posted,
                    expires_at=now + timedelta(days=30),
                    application_url=item.get("url") or "",
                    is_sample=False,
                )
            )
        return jobs


class LeverJobProvider(JobSourceAdapter):
    """Official public Lever Postings API adapter for permitted employer career sites."""

    provider_type = "lever"

    def fetch_jobs(self, config: dict) -> list[NormalizedJob]:
        companies = config.get("companies") or []
        if not companies:
            return []
        now = datetime.now(timezone.utc)
        jobs: list[NormalizedJob] = []
        for company in companies:
            url = f"https://api.lever.co/v0/postings/{company}"
            resp = httpx.get(url, params={"mode": "json"}, timeout=15.0)
            resp.raise_for_status()
            for item in (resp.json() or [])[:25]:
                desc = _strip_html(item.get("descriptionPlain") or item.get("description") or "")
                cats = item.get("categories") or {}
                loc = cats.get("location") or "Not specified"
                jobs.append(
                    NormalizedJob(
                        external_id=f"{company}:{item.get('id')}",
                        title=item.get("text", "Untitled Role"),
                        company=company.capitalize(),
                        description=desc[:4000],
                        location=loc,
                        work_mode=normalize_work_mode(f"{item.get('workplaceType', '')} {loc}"),
                        employment_type=cats.get("commitment") or "Full-time",
                        posted_at=now,
                        expires_at=now + timedelta(days=30),
                        application_url=item.get("hostedUrl") or "",
                        is_sample=False,
                    )
                )
        return jobs


class AdzunaJobProvider(JobSourceAdapter):
    """Official Adzuna API adapter (requires ADZUNA_APP_ID & ADZUNA_APP_KEY)."""

    provider_type = "adzuna"

    def fetch_jobs(self, config: dict) -> list[NormalizedJob]:
        settings = get_settings()
        if not settings.ADZUNA_APP_ID or not settings.ADZUNA_APP_KEY:
            logger.info("Adzuna credentials not configured; skipping Adzuna sync.")
            return []

        country = config.get("country", settings.ADZUNA_COUNTRY or "us")
        query = config.get("query", "software engineer")
        url = f"https://api.adzuna.com/v1/api/jobs/{country}/search/1"
        resp = httpx.get(
            url,
            params={
                "app_id": settings.ADZUNA_APP_ID,
                "app_key": settings.ADZUNA_APP_KEY,
                "what": query,
                "results_per_page": int(config.get("limit", 20)),
            },
            timeout=15.0,
        )
        resp.raise_for_status()
        payload = resp.json()
        now = datetime.now(timezone.utc)
        jobs: list[NormalizedJob] = []
        for item in payload.get("results", []):
            sal_min = item.get("salary_min")
            sal_max = item.get("salary_max")
            sal_text = f"{int(sal_min):,} - {int(sal_max):,}" if sal_min and sal_max else None
            loc = (item.get("location") or {}).get("display_name") or "Not specified"
            desc = _strip_html(item.get("description", ""))
            jobs.append(
                NormalizedJob(
                    external_id=str(item.get("id", "")),
                    title=item.get("title", "Untitled Role"),
                    company=(item.get("company") or {}).get("display_name") or "Unknown Company",
                    description=desc[:4000],
                    location=loc,
                    work_mode=normalize_work_mode(f"{item.get('title', '')} {desc}"),
                    salary_min=sal_min,
                    salary_max=sal_max,
                    salary_currency="USD" if country == "us" else None,
                    salary_text=sal_text,
                    employment_type=item.get("contract_time") or "Full-time",
                    posted_at=now,
                    expires_at=now + timedelta(days=30),
                    application_url=item.get("redirect_url") or "",
                    is_sample=False,
                )
            )
        return jobs


class GreenhouseJobProvider(JobSourceAdapter):
    """Official public Greenhouse Job Board API adapter for permitted employer boards."""

    provider_type = "greenhouse"

    def fetch_jobs(self, config: dict) -> list[NormalizedJob]:
        settings = get_settings()
        tokens = config.get("board_tokens") or settings.greenhouse_tokens_list
        if not tokens:
            return []

        now = datetime.now(timezone.utc)
        jobs: list[NormalizedJob] = []
        for token in tokens:
            url = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs"
            resp = httpx.get(url, params={"content": "true"}, timeout=15.0)
            resp.raise_for_status()
            payload = resp.json()
            for item in payload.get("jobs", [])[:25]:
                desc = _strip_html(item.get("content", ""))
                loc = (item.get("location") or {}).get("name") or "Not specified"
                jobs.append(
                    NormalizedJob(
                        external_id=f"{token}:{item.get('id')}",
                        title=item.get("title", "Untitled Role"),
                        company=token.capitalize(),
                        description=desc[:4000],
                        location=loc,
                        work_mode=normalize_work_mode(f"{loc} {desc}"),
                        posted_at=now,
                        expires_at=now + timedelta(days=30),
                        application_url=item.get("absolute_url") or "",
                        is_sample=False,
                    )
                )
        return jobs
