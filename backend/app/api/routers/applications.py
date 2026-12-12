from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.models import CandidateFeedback, CandidateProfile, JobApplication, JobListing, User
from app.db.session import get_db
from app.schemas.application import ApplicationCreate, ApplicationOut, ApplicationUpdate

router = APIRouter(prefix="/applications", tags=["Applications"])


@router.post("", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
def create_application(
    payload: ApplicationCreate,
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
        db.flush()

    job_title = payload.job_title
    company = payload.company
    application_url = payload.application_url

    if payload.job_listing_id:
        listing = db.query(JobListing).filter(JobListing.id == payload.job_listing_id).first()
        if not listing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job listing not found")
        job_title = job_title or listing.title
        company = company or listing.company
        application_url = application_url or listing.application_url

        db.add(
            CandidateFeedback(
                user_id=current_user.id,
                candidate_id=cand.id,
                job_listing_id=listing.id,
                feedback_type="applied",
            )
        )

    if not job_title or not company:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="job_title and company are required when job_listing_id is omitted.",
        )

    now = datetime.now(timezone.utc)
    app_row = JobApplication(
        user_id=current_user.id,
        candidate_id=cand.id,
        job_listing_id=payload.job_listing_id,
        job_title=job_title,
        company=company,
        application_url=application_url,
        status=payload.status,
        applied_at=now if payload.status == "Applied" else None,
        notes=payload.notes,
        timeline_json=[
            {
                "status": payload.status,
                "timestamp": now.isoformat(),
                "note": payload.notes or "Application created",
            }
        ],
    )
    db.add(app_row)
    db.commit()
    db.refresh(app_row)
    return app_row


@router.get("", response_model=list[ApplicationOut])
def list_applications(
    status_filter: str | None = Query(default=None, alias="status"),
    current_user: User = Depends(require_roles("job_seeker")),
    db: Session = Depends(get_db),
):
    q = db.query(JobApplication).filter(JobApplication.user_id == current_user.id)
    if status_filter:
        q = q.filter(JobApplication.status == status_filter)
    return q.order_by(JobApplication.updated_at.desc()).all()


@router.get("/stats")
def get_application_stats(
    current_user: User = Depends(require_roles("job_seeker")),
    db: Session = Depends(get_db),
):
    rows = db.query(JobApplication).filter(JobApplication.user_id == current_user.id).all()
    counts = {
        st: 0
        for st in ["Saved", "Interested", "Applied", "Interview", "Offer", "Rejected", "Withdrawn"]
    }
    for r in rows:
        counts[r.status] = counts.get(r.status, 0) + 1
    return {"total": len(rows), "by_status": counts}


@router.patch("/{application_id}", response_model=ApplicationOut)
def update_application(
    application_id: int,
    payload: ApplicationUpdate,
    current_user: User = Depends(require_roles("job_seeker")),
    db: Session = Depends(get_db),
):
    app_row = db.query(JobApplication).filter(JobApplication.id == application_id).first()
    if not app_row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")
    if app_row.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    now = datetime.now(timezone.utc)
    timeline = list(app_row.timeline_json or [])
    if payload.status and payload.status != app_row.status:
        app_row.status = payload.status
        if payload.status == "Applied" and not app_row.applied_at:
            app_row.applied_at = now
        timeline.append(
            {
                "status": payload.status,
                "timestamp": now.isoformat(),
                "note": payload.notes or f"Status updated to {payload.status}",
            }
        )
    elif payload.notes is not None:
        timeline.append(
            {
                "status": app_row.status,
                "timestamp": now.isoformat(),
                "note": payload.notes,
            }
        )

    if payload.notes is not None:
        app_row.notes = payload.notes
    app_row.timeline_json = timeline
    db.commit()
    db.refresh(app_row)
    return app_row


@router.delete("/{application_id}")
def delete_application(
    application_id: int,
    current_user: User = Depends(require_roles("job_seeker")),
    db: Session = Depends(get_db),
):
    app_row = db.query(JobApplication).filter(JobApplication.id == application_id).first()
    if not app_row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")
    if app_row.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    db.delete(app_row)
    db.commit()
    return {"message": "Application deleted"}
