from dataclasses import dataclass
import re
from threading import Lock
from typing import Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.models import (
    CandidateFeedback,
    CandidateJobMatch,
    CandidateProfile,
    JobDescription,
    JobListing,
)
from app.services.skill_extractor import normalize_skill_list

logger = get_logger("matching_engine")

_MODEL_LOCK = Lock()
_EMBEDDING_MODEL = None
_EMBEDDING_MODEL_TRIED = False


def get_semantic_model():
    """Lazy-load and cache SentenceTransformer('all-MiniLM-L6-v2') with TF-IDF fallback."""
    global _EMBEDDING_MODEL, _EMBEDDING_MODEL_TRIED
    settings = get_settings()
    if not settings.ENABLE_SEMANTIC_MODEL:
        return None
    if _EMBEDDING_MODEL_TRIED:
        return _EMBEDDING_MODEL

    with _MODEL_LOCK:
        if _EMBEDDING_MODEL_TRIED:
            return _EMBEDDING_MODEL
        _EMBEDDING_MODEL_TRIED = True
        try:
            from sentence_transformers import SentenceTransformer

            _EMBEDDING_MODEL = SentenceTransformer(settings.SEMANTIC_MODEL_NAME, device="cpu")
            logger.info("Loaded semantic embedding model: %s", settings.SEMANTIC_MODEL_NAME)
        except Exception as exc:
            logger.warning(
                "Semantic model '%s' unavailable (%s). Falling back to TF-IDF cosine similarity.",
                settings.SEMANTIC_MODEL_NAME,
                exc,
            )
            _EMBEDDING_MODEL = None
    return _EMBEDDING_MODEL


def compute_text_similarity(text_a: str, text_b: str) -> tuple[float, str]:
    """Compute similarity [0..100] between two texts using Sentence Transformers or TF-IDF fallback."""
    a = (text_a or "").strip()
    b = (text_b or "").strip()
    if not a or not b:
        return 0.0, "none"

    model = get_semantic_model()
    if model is not None:
        try:
            embs = model.encode([a[:4000], b[:4000]], normalize_embeddings=True)
            sim = float(embs[0] @ embs[1])
            return round(max(0.0, min(1.0, sim)) * 100.0, 2), "sentence_transformers"
        except Exception as exc:
            logger.warning("Embedding inference failed, using TF-IDF fallback: %s", exc)

    try:
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=3000)
        mat = vec.fit_transform([a, b])
        sim = float(cosine_similarity(mat[0:1], mat[1:2])[0][0])
        return round(max(0.0, min(1.0, sim)) * 100.0, 2), "tfidf_fallback"
    except Exception:
        return 0.0, "tfidf_fallback"


def _candidate_text_blob(candidate: CandidateProfile) -> str:
    parts: list[str] = []
    if candidate.headline:
        parts.append(candidate.headline)
    if candidate.summary:
        parts.append(candidate.summary)
    if candidate.skills:
        parts.append("Skills: " + ", ".join(s.canonical_name for s in candidate.skills))
    for exp in candidate.work_experience or []:
        parts.append(f"{exp.job_title} at {exp.company_name}. {exp.description or ''}")
    for edu in candidate.education or []:
        parts.append(f"{edu.degree or ''} {edu.field_of_study or ''} {edu.institution}")
    for proj in candidate.projects or []:
        parts.append(f"{proj.title} {proj.description or ''}")
    return "\n".join(p for p in parts if p).strip()


def _experience_score(candidate_years: Optional[float], min_years: Optional[float]) -> tuple[float, str]:
    if min_years is None or min_years <= 0:
        return 100.0, "No minimum experience specified"
    if candidate_years is None:
        return 45.0, f"Candidate experience not stated (role asks {min_years:g}+ yrs)"
    if candidate_years >= min_years:
        return 100.0, f"{candidate_years:g} yrs meets {min_years:g}+ yrs requirement"
    ratio = max(0.0, candidate_years / min_years)
    return round(ratio * 100.0, 2), f"{candidate_years:g} yrs vs {min_years:g}+ yrs requirement"


DEGREE_RANK = {
    "phd": 4, "ph.d": 4, "doctorate": 4,
    "master": 3, "m.s": 3, "ms": 3, "m.sc": 3, "m.tech": 3, "mba": 3,
    "bachelor": 2, "b.s": 2, "bs": 2, "b.sc": 2, "b.tech": 2, "b.e": 2, "b.a": 2,
    "associate": 1, "diploma": 1,
}


def _extract_degree_level(text: Optional[str]) -> int:
    if not text:
        return 0
    low = text.lower()
    best = 0
    for kw, rank in DEGREE_RANK.items():
        if re.search(rf"\b{re.escape(kw)}\b", low):
            best = max(best, rank)
    return best


def _education_score(candidate: CandidateProfile, requirement: Optional[str]) -> tuple[float, str]:
    if not requirement or not requirement.strip():
        return 100.0, "No specific education requirement listed"
    req_level = _extract_degree_level(requirement)
    cand_degrees = [f"{e.degree or ''} {e.field_of_study or ''}" for e in (candidate.education or [])]
    cand_level = max((_extract_degree_level(d) for d in cand_degrees), default=0)

    if req_level == 0:
        return (85.0 if cand_degrees else 50.0), "Education requirement checked"
    if cand_level == 0:
        return 45.0, "Education history not extracted"
    if cand_level >= req_level:
        return 100.0, "Meets or exceeds education requirement"
    return 65.0, "Partial education alignment"


def _location_score(
    cand_location: Optional[str],
    cand_work_mode: Optional[str],
    job_location: Optional[str],
    job_work_mode: Optional[str],
) -> float:
    c_mode = (cand_work_mode or "any").lower()
    j_mode = (job_work_mode or "any").lower()
    if j_mode == "remote":
        return 100.0
    if c_mode != "any" and j_mode != "not specified" and c_mode == j_mode:
        if c_mode == "remote":
            return 100.0
    if cand_location and job_location:
        c_city = cand_location.split(",")[0].strip().lower()
        j_city = job_location.split(",")[0].strip().lower()
        if c_city and j_city and (c_city in j_city or j_city in c_city):
            return 100.0
    if c_mode == "any":
        return 75.0
    if c_mode == j_mode:
        return 80.0
    return 45.0


def categorize_score(score: float) -> str:
    if score >= 75.0:
        return "Excellent Match"
    if score >= 50.0:
        return "Good Match"
    return "Potential Match"


@dataclass
class MatchEvaluation:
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
    weights_used: dict[str, float]


def evaluate_candidate_vs_requirements(
    db: Session,
    candidate: CandidateProfile,
    job_title: str,
    job_description_text: str,
    required_skills: list[str],
    preferred_skills: list[str],
    min_experience_years: Optional[float],
    education_requirement: Optional[str],
    job_location: Optional[str],
    job_work_mode: Optional[str],
    weights: dict[str, float],
    include_location: bool = False,
    feedback_boost: float = 0.0,
) -> MatchEvaluation:
    """Transparent, explainable compatibility evaluation using exact, synonym, and semantic matching."""
    cand_skills_canon = normalize_skill_list(db, [s.canonical_name for s in (candidate.skills or [])])
    cand_skill_set = {s.lower(): s for s in cand_skills_canon}

    req_norm = normalize_skill_list(db, required_skills or [])
    pref_norm = normalize_skill_list(db, preferred_skills or [])

    matched_req = [s for s in req_norm if s.lower() in cand_skill_set]
    missing_req = [s for s in req_norm if s.lower() not in cand_skill_set]
    matched_pref = [s for s in pref_norm if s.lower() in cand_skill_set]

    req_score = (len(matched_req) / len(req_norm) * 100.0) if req_norm else 80.0
    pref_score = (len(matched_pref) / len(pref_norm) * 100.0) if pref_norm else 75.0

    cand_blob = _candidate_text_blob(candidate)
    job_blob = f"{job_title}\n{job_description_text}\nRequired: {', '.join(req_norm)}\nPreferred: {', '.join(pref_norm)}"
    sem_score, sem_method = compute_text_similarity(cand_blob, job_blob)

    exp_score, exp_note = _experience_score(candidate.total_experience_years, min_experience_years)
    edu_score, edu_note = _education_score(candidate, education_requirement)
    loc_score = (
        _location_score(candidate.location, candidate.preferred_work_mode, job_location, job_work_mode)
        if include_location
        else 0.0
    )

    total_w = sum(weights.values()) or 100.0
    weighted = (
        req_score * weights.get("required_skills", 0.0)
        + pref_score * weights.get("preferred_skills", 0.0)
        + sem_score * weights.get("semantic_similarity", 0.0)
        + exp_score * weights.get("experience", 0.0)
        + edu_score * weights.get("education", 0.0)
        + (loc_score * weights.get("location", 0.0) if include_location else 0.0)
    ) / total_w

    overall = round(max(0.0, min(100.0, weighted + feedback_boost)), 2)
    category = categorize_score(overall)

    explanation_parts = [
        f"Matched {len(matched_req)}/{len(req_norm)} required skills ({round(req_score, 1)}%)" if req_norm else "No explicit required skills listed",
        f"{len(matched_pref)}/{len(pref_norm)} preferred skills" if pref_norm else "No preferred skills listed",
        f"Semantic alignment ({sem_method}): {round(sem_score, 1)}%",
        f"Experience: {exp_note}",
        f"Education: {edu_note}",
    ]
    if include_location:
        explanation_parts.append(f"Location/work-mode fit: {round(loc_score, 1)}%")
    if feedback_boost != 0.0:
        explanation_parts.append(f"Preference adjustment from your feedback: {feedback_boost:+.1f}")

    return MatchEvaluation(
        overall_score=overall,
        required_skill_score=round(req_score, 2),
        preferred_skill_score=round(pref_score, 2),
        semantic_score=round(sem_score, 2),
        experience_score=round(exp_score, 2),
        education_score=round(edu_score, 2),
        location_score=round(loc_score, 2),
        category=category,
        matched_skills=matched_req,
        missing_skills=missing_req,
        preferred_matched=matched_pref,
        explanation=" | ".join(explanation_parts),
        weights_used=weights,
    )


def match_candidate_to_jd(
    db: Session,
    candidate: CandidateProfile,
    jd: JobDescription,
    custom_weights: Optional[dict[str, float]] = None,
) -> CandidateJobMatch:
    """Compute and upsert CandidateJobMatch for a recruiter JobDescription."""
    default_weights = {
        "required_skills": 40.0,
        "preferred_skills": 20.0,
        "semantic_similarity": 15.0,
        "experience": 15.0,
        "education": 10.0,
    }
    weights = custom_weights or jd.weights_json or default_weights

    ev = evaluate_candidate_vs_requirements(
        db=db,
        candidate=candidate,
        job_title=jd.title,
        job_description_text=jd.description,
        required_skills=jd.required_skills_json,
        preferred_skills=jd.preferred_skills_json,
        min_experience_years=jd.min_experience_years,
        education_requirement=jd.education_requirement,
        job_location=jd.location,
        job_work_mode=jd.work_mode,
        weights=weights,
        include_location=False,
    )

    match = (
        db.query(CandidateJobMatch)
        .filter(
            CandidateJobMatch.candidate_id == candidate.id,
            CandidateJobMatch.job_description_id == jd.id,
        )
        .first()
    )
    if not match:
        match = CandidateJobMatch(candidate_id=candidate.id, job_description_id=jd.id, overall_score=ev.overall_score)
        db.add(match)

    match.overall_score = ev.overall_score
    match.required_skill_score = ev.required_skill_score
    match.preferred_skill_score = ev.preferred_skill_score
    match.semantic_score = ev.semantic_score
    match.experience_score = ev.experience_score
    match.education_score = ev.education_score
    match.location_score = ev.location_score
    match.category = ev.category
    match.matched_skills_json = ev.matched_skills
    match.missing_skills_json = ev.missing_skills
    match.preferred_matched_json = ev.preferred_matched
    match.explanation = ev.explanation
    match.weights_used_json = ev.weights_used
    db.commit()
    db.refresh(match)
    return match


def _feedback_affinity(db: Session, candidate_id: int) -> tuple[set[str], set[str], set[int]]:
    """Collect positively/negatively rated skills and hidden job IDs from user feedback."""
    rows = db.query(CandidateFeedback).filter(CandidateFeedback.candidate_id == candidate_id).all()
    liked_skills: set[str] = set()
    disliked_skills: set[str] = set()
    hidden_job_ids: set[int] = set()

    if not rows:
        return liked_skills, disliked_skills, hidden_job_ids

    listing_ids = [r.job_listing_id for r in rows]
    listings = {j.id: j for j in db.query(JobListing).filter(JobListing.id.in_(listing_ids)).all()}

    for fb in rows:
        if fb.feedback_type == "hidden":
            hidden_job_ids.add(fb.job_listing_id)
        listing = listings.get(fb.job_listing_id)
        if not listing:
            continue
        skills = {s.lower() for s in (listing.required_skills_json or [])}
        if fb.feedback_type in {"relevant", "saved", "applied"}:
            liked_skills.update(skills)
        elif fb.feedback_type == "not_relevant":
            disliked_skills.update(skills)
    return liked_skills, disliked_skills, hidden_job_ids


def refresh_recommendations_for_candidate(
    db: Session,
    candidate: CandidateProfile,
    custom_weights: Optional[dict[str, float]] = None,
) -> list[CandidateJobMatch]:
    """Recompute recommendations across all active JobListings for a job seeker."""
    weights = custom_weights or {
        "required_skills": 40.0,
        "semantic_similarity": 25.0,
        "experience": 15.0,
        "preferred_skills": 10.0,
        "education": 5.0,
        "location": 5.0,
    }
    listings = db.query(JobListing).filter(JobListing.is_expired == False).all()  # noqa: E712
    liked_skills, disliked_skills, hidden_job_ids = _feedback_affinity(db, candidate.id)

    matches: list[CandidateJobMatch] = []
    for listing in listings:
        req_lower = {s.lower() for s in (listing.required_skills_json or [])}
        boost = 0.0
        if req_lower & liked_skills:
            boost += 2.5
        if req_lower & disliked_skills:
            boost -= 4.0

        ev = evaluate_candidate_vs_requirements(
            db=db,
            candidate=candidate,
            job_title=listing.title,
            job_description_text=listing.description,
            required_skills=listing.required_skills_json,
            preferred_skills=listing.preferred_skills_json,
            min_experience_years=listing.min_experience_years,
            education_requirement=listing.education_requirement,
            job_location=listing.location,
            job_work_mode=listing.work_mode,
            weights=weights,
            include_location=True,
            feedback_boost=boost,
        )

        match = (
            db.query(CandidateJobMatch)
            .filter(
                CandidateJobMatch.candidate_id == candidate.id,
                CandidateJobMatch.job_listing_id == listing.id,
            )
            .first()
        )
        if not match:
            match = CandidateJobMatch(
                candidate_id=candidate.id,
                job_listing_id=listing.id,
                overall_score=ev.overall_score,
            )
            db.add(match)

        match.overall_score = ev.overall_score
        match.required_skill_score = ev.required_skill_score
        match.preferred_skill_score = ev.preferred_skill_score
        match.semantic_score = ev.semantic_score
        match.experience_score = ev.experience_score
        match.education_score = ev.education_score
        match.location_score = ev.location_score
        match.category = ev.category
        match.matched_skills_json = ev.matched_skills
        match.missing_skills_json = ev.missing_skills
        match.preferred_matched_json = ev.preferred_matched
        match.explanation = ev.explanation
        match.weights_used_json = ev.weights_used
        if listing.id in hidden_job_ids:
            match.is_hidden = True
        matches.append(match)

    db.commit()
    return matches
