from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.models import (
    CandidateFeedback,
    CandidateJobMatch,
    CandidateProfile,
    JobApplication,
    JobDescription,
    JobListing,
    SavedJob,
    User,
)
from app.db.session import get_db
from app.schemas.job import (
    JobDescriptionCreate,
    JobDescriptionOut,
    JobDescriptionUpdate,
    JobFeedbackRequest,
    JobListingOut,
    JobRecommendationOut,
    SaveJobRequest,
)
from app.services.matching_engine import refresh_recommendations_for_candidate
from app.services.skill_extractor import normalize_skill_list

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.get("/recommended", response_model=list[JobRecommendationOut])
def get_recommended_jobs(
    category: Optional[str] = None,
    work_mode: Optional[str] = None,
    min_score: float = Query(default=0.0, ge=0, le=100),
    include_hidden: bool = False,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(require_roles("job_seeker")),
    db: Session = Depends(get_db),
):
    cand = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if not cand:
        cand = CandidateProfile(
            user_id=current_user.id,
            full_name=current_user.full_name,
            email=current_user.email,
        )
        db.add(cand)
        db.commit()
        db.refresh(cand)

    existing_count = (
        db.query(CandidateJobMatch)
        .filter(
            CandidateJobMatch.candidate_id == cand.id,
            CandidateJobMatch.job_listing_id.isnot(None),
        )
        .count()
    )
    if existing_count == 0:
        refresh_recommendations_for_candidate(db, cand)

    q = (
        db.query(CandidateJobMatch, JobListing)
        .join(JobListing, CandidateJobMatch.job_listing_id == JobListing.id)
        .filter(
            CandidateJobMatch.candidate_id == cand.id,
            JobListing.is_expired == False,  # noqa: E712
            CandidateJobMatch.overall_score >= min_score,
        )
    )
    if not include_hidden:
        q = q.filter(CandidateJobMatch.is_hidden == False)  # noqa: E712
    if category:
        q = q.filter(CandidateJobMatch.category == category)
    if work_mode:
        q = q.filter(func.lower(JobListing.work_mode) == work_mode.strip().lower())

    rows = (
        q.order_by(CandidateJobMatch.overall_score.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    saved_ids = {
        s.job_listing_id
        for s in db.query(SavedJob).filter(SavedJob.user_id == current_user.id).all()
    }
    applied_ids = {
        a.job_listing_id
        for a in db.query(JobApplication)
        .filter(
            JobApplication.user_id == current_user.id,
            JobApplication.job_listing_id.isnot(None),
            JobApplication.status != "Saved",
        )
        .all()
    }

    return [
        JobRecommendationOut(
            job=JobListingOut.model_validate(listing),
            overall_score=match.overall_score,
            required_skill_score=match.required_skill_score,
            preferred_skill_score=match.preferred_skill_score,
            semantic_score=match.semantic_score,
            experience_score=match.experience_score,
            education_score=match.education_score,
            location_score=match.location_score,
            category=match.category,
            matched_skills=match.matched_skills_json,
            missing_skills=match.missing_skills_json,
            preferred_matched=match.preferred_matched_json,
            explanation=match.explanation,
            is_saved=listing.id in saved_ids,
            is_applied=listing.id in applied_ids,
            is_hidden=match.is_hidden,
        )
        for match, listing in rows
    ]


@router.post("/recommended/refresh")
def trigger_my_recommendations_refresh(
    current_user: User = Depends(require_roles("job_seeker")),
    db: Session = Depends(get_db),
):
    cand = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if not cand:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate profile not found")
    matches = refresh_recommendations_for_candidate(db, cand)
    return {"refreshed_count": len(matches)}


@router.get("/listings", response_model=list[JobListingOut])
def list_discovered_jobs(
    search: Optional[str] = None,
    work_mode: Optional[str] = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(JobListing).filter(JobListing.is_expired == False)  # noqa: E712
    if work_mode:
        q = q.filter(func.lower(JobListing.work_mode) == work_mode.strip().lower())
    if search:
        term = f"%{search.strip().lower()}%"
        q = q.filter(
            func.lower(JobListing.title).like(term)
            | func.lower(JobListing.company).like(term)
            | func.lower(JobListing.location).like(term)
        )
    return q.order_by(JobListing.posted_at.desc()).offset(skip).limit(limit).all()


@router.get("/saved")
def list_saved_jobs(
    current_user: User = Depends(require_roles("job_seeker")),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(SavedJob, JobListing)
        .join(JobListing, SavedJob.job_listing_id == JobListing.id)
        .filter(SavedJob.user_id == current_user.id)
        .order_by(SavedJob.created_at.desc())
        .all()
    )
    return [
        {
            "saved_id": s.id,
            "notes": s.notes,
            "reminder_at": s.reminder_at.isoformat() if s.reminder_at else None,
            "reminder_sent": s.reminder_sent,
            "created_at": s.created_at.isoformat() if s.created_at else None,
            "job": JobListingOut.model_validate(j),
        }
        for s, j in rows
    ]


@router.get("", response_model=list[JobDescriptionOut])
def list_job_descriptions(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    q = db.query(JobDescription)
    if current_user.role == "recruiter":
        q = q.filter(JobDescription.recruiter_id == current_user.id)
    if status_filter:
        q = q.filter(JobDescription.status == status_filter)
    return q.order_by(JobDescription.created_at.desc()).offset(skip).limit(limit).all()


@router.post("", response_model=JobDescriptionOut, status_code=status.HTTP_201_CREATED)
def create_job_description(
    payload: JobDescriptionCreate,
    current_user: User = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    req_norm = normalize_skill_list(db, payload.required_skills)
    pref_norm = normalize_skill_list(db, payload.preferred_skills)
    weights = (
        payload.weights.model_dump()
        if payload.weights
        else {
            "required_skills": 40.0,
            "preferred_skills": 20.0,
            "semantic_similarity": 15.0,
            "experience": 15.0,
            "education": 10.0,
        }
    )

    jd = JobDescription(
        recruiter_id=current_user.id,
        title=payload.title.strip(),
        company_name=payload.company_name.strip(),
        description=payload.description.strip(),
        required_skills_json=req_norm,
        preferred_skills_json=pref_norm,
        min_experience_years=payload.min_experience_years,
        education_requirement=payload.education_requirement,
        location=payload.location,
        work_mode=payload.work_mode,
        salary_min=payload.salary_min,
        salary_max=payload.salary_max,
        salary_currency=payload.salary_currency,
        weights_json=weights,
        status="open",
    )
    db.add(jd)
    db.commit()
    db.refresh(jd)
    return jd


@router.get("/{job_id}")
def get_job_by_id(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role in {"recruiter", "admin"}:
        jd = db.query(JobDescription).filter(JobDescription.id == job_id).first()
        if jd:
            if current_user.role == "recruiter" and jd.recruiter_id != current_user.id:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
            return JobDescriptionOut.model_validate(jd)

    listing = db.query(JobListing).filter(JobListing.id == job_id).first()
    if not listing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return JobListingOut.model_validate(listing)


@router.patch("/{job_id}", response_model=JobDescriptionOut)
def update_job_description(
    job_id: int,
    payload: JobDescriptionUpdate,
    current_user: User = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    jd = db.query(JobDescription).filter(JobDescription.id == job_id).first()
    if not jd:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found")
    if current_user.role == "recruiter" and jd.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    data = payload.model_dump(exclude_unset=True)
    if "required_skills" in data:
        jd.required_skills_json = normalize_skill_list(db, data.pop("required_skills") or [])
    if "preferred_skills" in data:
        jd.preferred_skills_json = normalize_skill_list(db, data.pop("preferred_skills") or [])
    if "weights" in data and data["weights"] is not None:
        jd.weights_json = data.pop("weights")
    for k, v in data.items():
        setattr(jd, k, v)
    db.commit()
    db.refresh(jd)
    return jd


@router.delete("/{job_id}")
def delete_job_description(
    job_id: int,
    current_user: User = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    jd = db.query(JobDescription).filter(JobDescription.id == job_id).first()
    if not jd:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found")
    if current_user.role == "recruiter" and jd.recruiter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    db.delete(jd)
    db.commit()
    return {"message": "Job description deleted"}


@router.post("/{job_id}/save")
def save_job_listing(
    job_id: int,
    payload: Optional[SaveJobRequest] = None,
    current_user: User = Depends(require_roles("job_seeker")),
    db: Session = Depends(get_db),
):
    listing = db.query(JobListing).filter(JobListing.id == job_id).first()
    if not listing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job listing not found")

    saved = (
        db.query(SavedJob)
        .filter(SavedJob.user_id == current_user.id, SavedJob.job_listing_id == job_id)
        .first()
    )
    if not saved:
        saved = SavedJob(user_id=current_user.id, job_listing_id=job_id)
        db.add(saved)
    if payload:
        if payload.notes is not None:
            saved.notes = payload.notes
        if payload.reminder_at is not None:
            saved.reminder_at = payload.reminder_at
            saved.reminder_sent = False

    cand = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if cand:
        db.add(
            CandidateFeedback(
                user_id=current_user.id,
                candidate_id=cand.id,
                job_listing_id=job_id,
                feedback_type="saved",
            )
        )
    db.commit()
    return {"message": "Job saved", "job_id": job_id}


@router.delete("/{job_id}/save")
def unsave_job_listing(
    job_id: int,
    current_user: User = Depends(require_roles("job_seeker")),
    db: Session = Depends(get_db),
):
    saved = (
        db.query(SavedJob)
        .filter(SavedJob.user_id == current_user.id, SavedJob.job_listing_id == job_id)
        .first()
    )
    if saved:
        db.delete(saved)
        db.commit()
    return {"message": "Job removed from saved list"}


@router.post("/{job_id}/hide")
def hide_job_recommendation(
    job_id: int,
    current_user: User = Depends(require_roles("job_seeker")),
    db: Session = Depends(get_db),
):
    cand = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if not cand:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate profile not found")

    match = (
        db.query(CandidateJobMatch)
        .filter(
            CandidateJobMatch.candidate_id == cand.id,
            CandidateJobMatch.job_listing_id == job_id,
        )
        .first()
    )
    if match:
        match.is_hidden = True
    db.add(
        CandidateFeedback(
            user_id=current_user.id,
            candidate_id=cand.id,
            job_listing_id=job_id,
            feedback_type="hidden",
        )
    )
    db.commit()
    return {"message": "Recommendation hidden"}


@router.post("/{job_id}/feedback")
def submit_recommendation_feedback(
    job_id: int,
    payload: JobFeedbackRequest,
    current_user: User = Depends(require_roles("job_seeker")),
    db: Session = Depends(get_db),
):
    listing = db.query(JobListing).filter(JobListing.id == job_id).first()
    if not listing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job listing not found")
    cand = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if not cand:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate profile not found")

    db.add(
        CandidateFeedback(
            user_id=current_user.id,
            candidate_id=cand.id,
            job_listing_id=job_id,
            feedback_type=payload.feedback_type,
            reason=payload.reason,
        )
    )
    db.commit()
    refresh_recommendations_for_candidate(db, cand)
    return {"message": "Feedback recorded and recommendations updated"}
