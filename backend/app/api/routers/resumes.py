from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import check_upload_rate_limit, ensure_candidate_access, get_current_user, require_roles
from app.db.models import CandidateProfile, ExtractedSkill, Resume, User
from app.db.session import get_db
from app.schemas.resume import BulkUploadResultItem, ResumeOut, SkillCorrectionRequest, SkillOut
from app.services.document_extractor import (
    CorruptedDocumentError,
    DocumentValidationError,
    EmptyDocumentError,
)
from app.services.matching_engine import refresh_recommendations_for_candidate
from app.services.resume_processor import ingest_resume_upload, reprocess_resume
from app.services.skill_extractor import normalize_skill_name

router = APIRouter(prefix="/resumes", tags=["Resumes"])


@router.post("/upload", response_model=ResumeOut, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    candidate_id: Optional[int] = Query(default=None),
    _: None = Depends(check_upload_rate_limit),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    content = await file.read()
    try:
        resume, candidate = ingest_resume_upload(
            db=db,
            filename=file.filename or "resume",
            content=content,
            uploaded_by_user_id=current_user.id,
            role=current_user.role,
            candidate_id=candidate_id,
        )
    except (DocumentValidationError, EmptyDocumentError, CorruptedDocumentError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if current_user.role == "job_seeker":
        refresh_recommendations_for_candidate(db, candidate)

    return resume


@router.post("/bulk-upload", response_model=list[BulkUploadResultItem])
async def bulk_upload_resumes(
    files: list[UploadFile] = File(...),
    _: None = Depends(check_upload_rate_limit),
    current_user: User = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    results: list[BulkUploadResultItem] = []
    for f in files:
        content = await f.read()
        try:
            resume, candidate = ingest_resume_upload(
                db=db,
                filename=f.filename or "resume",
                content=content,
                uploaded_by_user_id=current_user.id,
                role=current_user.role,
            )
            results.append(
                BulkUploadResultItem(
                    filename=f.filename or "resume",
                    status="completed",
                    resume_id=resume.id,
                    candidate_id=candidate.id,
                )
            )
        except Exception as exc:
            results.append(
                BulkUploadResultItem(
                    filename=f.filename or "resume",
                    status="failed",
                    error=str(exc),
                )
            )
    return results


@router.get("", response_model=list[ResumeOut])
def list_resumes(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Resume).join(CandidateProfile, Resume.candidate_id == CandidateProfile.id)
    if current_user.role == "job_seeker":
        q = q.filter(CandidateProfile.user_id == current_user.id)
    elif current_user.role == "recruiter":
        q = q.filter(CandidateProfile.owner_recruiter_id == current_user.id)
    return q.order_by(Resume.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/{resume_id}", response_model=ResumeOut)
def get_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    candidate = db.query(CandidateProfile).filter(CandidateProfile.id == resume.candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found")
    ensure_candidate_access(candidate, current_user)
    return resume


@router.get("/{resume_id}/download")
def download_original_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    candidate = db.query(CandidateProfile).filter(CandidateProfile.id == resume.candidate_id).first()
    ensure_candidate_access(candidate, current_user)
    path = Path(resume.file_path)
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Original file missing on disk")
    return FileResponse(path=str(path), filename=resume.original_filename)


@router.delete("/{resume_id}")
def delete_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    candidate = db.query(CandidateProfile).filter(CandidateProfile.id == resume.candidate_id).first()
    ensure_candidate_access(candidate, current_user)

    Path(resume.file_path).unlink(missing_ok=True)
    db.delete(resume)
    db.commit()
    return {"message": "Resume deleted"}


@router.post("/{resume_id}/reprocess", response_model=ResumeOut)
def reprocess_existing_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    candidate = db.query(CandidateProfile).filter(CandidateProfile.id == resume.candidate_id).first()
    ensure_candidate_access(candidate, current_user)

    try:
        updated = reprocess_resume(db, resume)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    if current_user.role == "job_seeker":
        refresh_recommendations_for_candidate(db, candidate)
    return updated


@router.put("/{resume_id}/skills", response_model=list[SkillOut])
def correct_resume_skills(
    resume_id: int,
    payload: SkillCorrectionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    candidate = db.query(CandidateProfile).filter(CandidateProfile.id == resume.candidate_id).first()
    ensure_candidate_access(candidate, current_user)

    db.query(ExtractedSkill).filter(ExtractedSkill.candidate_id == candidate.id).delete(
        synchronize_session=False
    )
    seen: set[str] = set()
    created_skills: list[ExtractedSkill] = []
    for raw in payload.skills:
        s = raw.strip()
        if not s:
            continue
        canonical, category = normalize_skill_name(db, s)
        if canonical.lower() in seen:
            continue
        seen.add(canonical.lower())
        skill = ExtractedSkill(
            candidate_id=candidate.id,
            resume_id=resume.id,
            skill_name=s,
            canonical_name=canonical,
            category=category,
            source="manual",
            is_verified=True,
            confidence=1.0,
        )
        db.add(skill)
        created_skills.append(skill)
    db.commit()
    for sk in created_skills:
        db.refresh(sk)

    if current_user.role == "job_seeker":
        refresh_recommendations_for_candidate(db, candidate)
    return created_skills
