from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import ensure_candidate_access, get_current_user, require_roles
from app.db.models import CandidateJobMatch, CandidateProfile, JobDescription, JobListing, User
from app.db.session import get_db
from app.schemas.matching import AnalyzeMatchRequest, MatchBreakdownOut
from app.services.matching_engine import (
    evaluate_candidate_vs_requirements,
    match_candidate_to_jd,
    refresh_recommendations_for_candidate,
)

router = APIRouter(prefix="/matching", tags=["Matching Engine"])


@router.post("/analyze", response_model=MatchBreakdownOut)
def analyze_match(
    payload: AnalyzeMatchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    candidate = db.query(CandidateProfile).filter(CandidateProfile.id == payload.candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found")
    ensure_candidate_access(candidate, current_user)

    if payload.job_description_id:
        jd = db.query(JobDescription).filter(JobDescription.id == payload.job_description_id).first()
        if not jd:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found")
        if current_user.role == "recruiter" and jd.recruiter_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
        m = match_candidate_to_jd(db, candidate, jd, custom_weights=payload.custom_weights)
        return MatchBreakdownOut(
            candidate_id=candidate.id,
            candidate_name=candidate.full_name,
            candidate_headline=candidate.headline,
            candidate_experience_years=candidate.total_experience_years,
            candidate_stage=candidate.hiring_stage,
            job_description_id=jd.id,
            overall_score=m.overall_score,
            required_skill_score=m.required_skill_score,
            preferred_skill_score=m.preferred_skill_score,
            semantic_score=m.semantic_score,
            experience_score=m.experience_score,
            education_score=m.education_score,
            location_score=m.location_score,
            category=m.category,
            matched_skills=m.matched_skills_json,
            missing_skills=m.missing_skills_json,
            preferred_matched=m.preferred_matched_json,
            explanation=m.explanation,
            weights_used=m.weights_used_json,
        )

    if payload.job_listing_id:
        listing = db.query(JobListing).filter(JobListing.id == payload.job_listing_id).first()
        if not listing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job listing not found")
        weights = payload.custom_weights or {
            "required_skills": 40.0,
            "semantic_similarity": 25.0,
            "experience": 15.0,
            "preferred_skills": 10.0,
            "education": 5.0,
            "location": 5.0,
        }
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
        )
        return MatchBreakdownOut(
            candidate_id=candidate.id,
            candidate_name=candidate.full_name,
            job_listing_id=listing.id,
            overall_score=ev.overall_score,
            required_skill_score=ev.required_skill_score,
            preferred_skill_score=ev.preferred_skill_score,
            semantic_score=ev.semantic_score,
            experience_score=ev.experience_score,
            education_score=ev.education_score,
            location_score=ev.location_score,
            category=ev.category,
            matched_skills=ev.matched_skills,
            missing_skills=ev.missing_skills,
            preferred_matched=ev.preferred_matched,
            explanation=ev.explanation,
            weights_used=ev.weights_used,
        )

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Either job_description_id or job_listing_id must be provided.",
    )


@router.get("/candidates/{job_id}", response_model=list[MatchBreakdownOut])
def match_candidates_for_job(
    job_id: int,
    recompute: bool = Query(default=True),
    current_user: User = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    jd = db.query(JobDescription).filter(JobDescription.id == job_id).first()
    if not jd:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found")
    if current_user.role == "recruiter" and jd.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    cand_q = db.query(CandidateProfile)
    if current_user.role == "recruiter":
        cand_q = cand_q.filter(CandidateProfile.owner_recruiter_id == current_user.id)
    candidates = cand_q.all()

    results: list[MatchBreakdownOut] = []
    for c in candidates:
        m = (
            db.query(CandidateJobMatch)
            .filter(
                CandidateJobMatch.candidate_id == c.id,
                CandidateJobMatch.job_description_id == jd.id,
            )
            .first()
        )
        if recompute or not m:
            m = match_candidate_to_jd(db, c, jd)

        results.append(
            MatchBreakdownOut(
                candidate_id=c.id,
                candidate_name=c.full_name,
                candidate_headline=c.headline,
                candidate_experience_years=c.total_experience_years,
                candidate_stage=c.hiring_stage,
                job_description_id=jd.id,
                overall_score=m.overall_score,
                required_skill_score=m.required_skill_score,
                preferred_skill_score=m.preferred_skill_score,
                semantic_score=m.semantic_score,
                experience_score=m.experience_score,
                education_score=m.education_score,
                location_score=m.location_score,
                category=m.category,
                matched_skills=m.matched_skills_json,
                missing_skills=m.missing_skills_json,
                preferred_matched=m.preferred_matched_json,
                explanation=m.explanation,
                weights_used=m.weights_used_json,
            )
        )

    results.sort(key=lambda r: r.overall_score, reverse=True)
    return results


@router.get("/jobs/{candidate_id}", response_model=list[MatchBreakdownOut])
def match_jobs_for_candidate(
    candidate_id: int,
    recompute: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    candidate = db.query(CandidateProfile).filter(CandidateProfile.id == candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found")
    ensure_candidate_access(candidate, current_user)

    if recompute:
        refresh_recommendations_for_candidate(db, candidate)

    matches = (
        db.query(CandidateJobMatch)
        .filter(
            CandidateJobMatch.candidate_id == candidate.id,
            CandidateJobMatch.job_listing_id.isnot(None),
            CandidateJobMatch.is_hidden == False,  # noqa: E712
        )
        .order_by(CandidateJobMatch.overall_score.desc())
        .all()
    )
    return [
        MatchBreakdownOut(
            candidate_id=candidate.id,
            candidate_name=candidate.full_name,
            job_listing_id=m.job_listing_id,
            overall_score=m.overall_score,
            required_skill_score=m.required_skill_score,
            preferred_skill_score=m.preferred_skill_score,
            semantic_score=m.semantic_score,
            experience_score=m.experience_score,
            education_score=m.education_score,
            location_score=m.location_score,
            category=m.category,
            matched_skills=m.matched_skills_json,
            missing_skills=m.missing_skills_json,
            preferred_matched=m.preferred_matched_json,
            explanation=m.explanation,
            weights_used=m.weights_used_json,
        )
        for m in matches
    ]
