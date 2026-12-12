from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import ensure_candidate_access, get_current_user, require_roles
from app.db.models import (
    CandidateJobMatch,
    CandidateProfile,
    Education,
    ExtractedSkill,
    Resume,
    User,
)
from app.db.session import get_db
from app.schemas.candidate import (
    CandidateCompareRequest,
    CandidateDetailOut,
    CandidateSummaryOut,
    CandidateUpdateRequest,
    StageUpdateRequest,
)
from app.schemas.resume import SkillCorrectionRequest, SkillOut
from app.services.exports import (
    export_candidates_csv,
    export_candidates_excel,
    generate_candidate_pdf_report,
)
from app.services.matching_engine import match_candidate_to_jd, refresh_recommendations_for_candidate
from app.services.skill_extractor import normalize_skill_name

router = APIRouter(prefix="/candidates", tags=["Candidates"])


def _scoped_candidate_query(db: Session, user: User):
    q = db.query(CandidateProfile)
    if user.role == "admin":
        return q
    if user.role == "recruiter":
        return q.filter(CandidateProfile.owner_recruiter_id == user.id)
    return q.filter(CandidateProfile.user_id == user.id)


@router.get("/dashboard/stats")
def get_recruiter_dashboard_stats(
    current_user: User = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    q = _scoped_candidate_query(db, current_user)
    total_candidates = q.count()
    shortlisted = q.filter(CandidateProfile.hiring_stage == "shortlisted").count()
    rejected = q.filter(CandidateProfile.hiring_stage == "rejected").count()
    pending = q.filter(CandidateProfile.hiring_stage.in_(["new", "reviewing"])).count()

    cand_ids = [c.id for c in q.with_entities(CandidateProfile.id).all()]
    total_resumes = (
        db.query(Resume).filter(Resume.candidate_id.in_(cand_ids)).count()
        if cand_ids
        else 0
    )
    avg_score = (
        db.query(func.avg(CandidateJobMatch.overall_score))
        .filter(
            CandidateJobMatch.candidate_id.in_(cand_ids),
            CandidateJobMatch.job_description_id.isnot(None),
        )
        .scalar()
        if cand_ids
        else None
    )

    recent = q.order_by(CandidateProfile.updated_at.desc()).limit(5).all()
    stage_counts = {}
    for st in ["new", "reviewing", "shortlisted", "interview", "offer", "rejected", "hired"]:
        stage_counts[st] = q.filter(CandidateProfile.hiring_stage == st).count()

    return {
        "total_candidates": total_candidates,
        "total_resumes": total_resumes,
        "shortlisted_candidates": shortlisted,
        "rejected_candidates": rejected,
        "pending_reviews": pending,
        "average_compatibility_score": round(float(avg_score), 1) if avg_score is not None else 0.0,
        "stage_breakdown": stage_counts,
        "recent_activity": [
            {
                "id": c.id,
                "full_name": c.full_name,
                "headline": c.headline,
                "hiring_stage": c.hiring_stage,
                "updated_at": c.updated_at.isoformat() if c.updated_at else None,
            }
            for c in recent
        ],
    }


@router.get("/export/csv")
def export_csv(
    stage: Optional[str] = None,
    current_user: User = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    q = _scoped_candidate_query(db, current_user)
    if stage:
        q = q.filter(CandidateProfile.hiring_stage == stage)
    data = export_candidates_csv(q.order_by(CandidateProfile.created_at.desc()).all())
    return Response(
        content=data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=candidates.csv"},
    )


@router.get("/export/xlsx")
def export_xlsx(
    stage: Optional[str] = None,
    current_user: User = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    q = _scoped_candidate_query(db, current_user)
    if stage:
        q = q.filter(CandidateProfile.hiring_stage == stage)
    data = export_candidates_excel(q.order_by(CandidateProfile.created_at.desc()).all())
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=candidates.xlsx"},
    )


@router.post("/compare")
def compare_candidates(
    payload: CandidateCompareRequest,
    current_user: User = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    candidates = (
        db.query(CandidateProfile)
        .filter(CandidateProfile.id.in_(payload.candidate_ids))
        .all()
    )
    for c in candidates:
        ensure_candidate_access(c, current_user)

    results = []
    for c in candidates:
        match_data = None
        if payload.job_description_id:
            m = (
                db.query(CandidateJobMatch)
                .filter(
                    CandidateJobMatch.candidate_id == c.id,
                    CandidateJobMatch.job_description_id == payload.job_description_id,
                )
                .first()
            )
            if m:
                match_data = {
                    "overall_score": m.overall_score,
                    "matched_skills": m.matched_skills_json,
                    "missing_skills": m.missing_skills_json,
                    "category": m.category,
                }
        results.append(
            {
                "id": c.id,
                "full_name": c.full_name,
                "headline": c.headline,
                "total_experience_years": c.total_experience_years,
                "hiring_stage": c.hiring_stage,
                "location": c.location,
                "skills": [s.canonical_name for s in c.skills],
                "education": [
                    f"{e.degree or 'Degree'} ({e.institution})" for e in c.education
                ],
                "match": match_data,
            }
        )
    return {"candidates": results}


@router.get("", response_model=list[CandidateSummaryOut])
def list_candidates(
    search: Optional[str] = None,
    skill: Optional[str] = None,
    education: Optional[str] = None,
    min_experience: Optional[float] = Query(default=None, ge=0),
    stage: Optional[str] = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = _scoped_candidate_query(db, current_user)

    if stage:
        q = q.filter(CandidateProfile.hiring_stage == stage)
    if min_experience is not None:
        q = q.filter(CandidateProfile.total_experience_years >= min_experience)
    if skill:
        q = q.join(ExtractedSkill, CandidateProfile.id == ExtractedSkill.candidate_id).filter(
            func.lower(ExtractedSkill.canonical_name).contains(skill.strip().lower())
        )
    if education:
        q = q.join(Education, CandidateProfile.id == Education.candidate_id).filter(
            func.lower(func.coalesce(Education.degree, "") + " " + Education.institution).contains(
                education.strip().lower()
            )
        )
    if search:
        term = f"%{search.strip().lower()}%"
        skill_cand_ids = [
            row[0]
            for row in db.query(ExtractedSkill.candidate_id)
            .filter(func.lower(ExtractedSkill.canonical_name).like(term))
            .all()
        ]
        q = q.filter(
            func.lower(CandidateProfile.full_name).like(term)
            | func.lower(func.coalesce(CandidateProfile.headline, "")).like(term)
            | CandidateProfile.id.in_(skill_cand_ids)
        )

    return q.distinct().order_by(CandidateProfile.updated_at.desc()).offset(skip).limit(limit).all()


@router.get("/me/profile", response_model=CandidateDetailOut)
def get_my_candidate_profile(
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
    return cand


@router.get("/{candidate_id}", response_model=CandidateDetailOut)
def get_candidate_detail(
    candidate_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cand = db.query(CandidateProfile).filter(CandidateProfile.id == candidate_id).first()
    if not cand:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found")
    ensure_candidate_access(cand, current_user)
    return cand


@router.patch("/{candidate_id}", response_model=CandidateDetailOut)
def update_candidate(
    candidate_id: int,
    payload: CandidateUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cand = db.query(CandidateProfile).filter(CandidateProfile.id == candidate_id).first()
    if not cand:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found")
    ensure_candidate_access(cand, current_user)

    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(cand, field, val)
    db.commit()
    db.refresh(cand)

    if current_user.role == "job_seeker":
        refresh_recommendations_for_candidate(db, cand)
    return cand


@router.patch("/{candidate_id}/stage", response_model=CandidateSummaryOut)
def update_candidate_stage(
    candidate_id: int,
    payload: StageUpdateRequest,
    current_user: User = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    cand = db.query(CandidateProfile).filter(CandidateProfile.id == candidate_id).first()
    if not cand:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found")
    ensure_candidate_access(cand, current_user)

    cand.hiring_stage = payload.hiring_stage
    if payload.notes is not None:
        cand.recruiter_notes = payload.notes
    db.commit()
    db.refresh(cand)
    return cand


@router.put("/{candidate_id}/skills", response_model=list[SkillOut])
def update_candidate_skills(
    candidate_id: int,
    payload: SkillCorrectionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cand = db.query(CandidateProfile).filter(CandidateProfile.id == candidate_id).first()
    if not cand:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found")
    ensure_candidate_access(cand, current_user)

    db.query(ExtractedSkill).filter(ExtractedSkill.candidate_id == cand.id).delete(
        synchronize_session=False
    )
    seen: set[str] = set()
    created: list[ExtractedSkill] = []
    for raw in payload.skills:
        s = raw.strip()
        if not s:
            continue
        canonical, category = normalize_skill_name(db, s)
        if canonical.lower() in seen:
            continue
        seen.add(canonical.lower())
        sk = ExtractedSkill(
            candidate_id=cand.id,
            skill_name=s,
            canonical_name=canonical,
            category=category,
            source="manual",
            is_verified=True,
            confidence=1.0,
        )
        db.add(sk)
        created.append(sk)
    db.commit()
    for sk in created:
        db.refresh(sk)

    if current_user.role == "job_seeker":
        refresh_recommendations_for_candidate(db, cand)
    return created


@router.get("/{candidate_id}/report/pdf")
def download_candidate_pdf_report(
    candidate_id: int,
    current_user: User = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    cand = db.query(CandidateProfile).filter(CandidateProfile.id == candidate_id).first()
    if not cand:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found")
    ensure_candidate_access(cand, current_user)

    matches = (
        db.query(CandidateJobMatch)
        .filter(
            CandidateJobMatch.candidate_id == cand.id,
            CandidateJobMatch.job_description_id.isnot(None),
        )
        .order_by(CandidateJobMatch.overall_score.desc())
        .all()
    )
    pdf_bytes = generate_candidate_pdf_report(cand, matches)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=candidate_{cand.id}_report.pdf"},
    )
