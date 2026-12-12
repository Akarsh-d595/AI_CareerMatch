from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.config import get_settings
from app.db.models import AutomationRun, JobSource, User
from app.db.session import SessionLocal, get_db
from app.schemas.automation import AutomationRunOut, JobSourceOut, JobSourceUpdate
from app.services.automation import get_scheduler_status
from app.services.job_discovery.service import run_job_discovery
from app.services.notifications import dispatch_application_reminders, dispatch_job_alerts

router = APIRouter(prefix="/automation", tags=["Automation & Admin"])


def _bg_discovery():
    db = SessionLocal()
    try:
        run_job_discovery(db)
    finally:
        db.close()


def _bg_alerts():
    db = SessionLocal()
    try:
        dispatch_job_alerts(db)
        dispatch_application_reminders(db)
    finally:
        db.close()


@router.get("/status")
def get_automation_status(
    _: User = Depends(require_roles("admin", "recruiter")),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    status_info = get_scheduler_status(db)
    status_info["credentials_status"] = {
        "adzuna_configured": bool(settings.ADZUNA_APP_ID and settings.ADZUNA_APP_KEY),
        "greenhouse_tokens_configured": bool(settings.greenhouse_tokens_list),
        "email_provider": settings.EMAIL_PROVIDER,
        "resend_configured": bool(settings.RESEND_API_KEY),
        "smtp_configured": bool(settings.SMTP_HOST),
    }
    return status_info


@router.get("/history", response_model=list[AutomationRunOut])
def get_automation_history(
    limit: int = Query(default=30, ge=1, le=200),
    _: User = Depends(require_roles("admin", "recruiter")),
    db: Session = Depends(get_db),
):
    return (
        db.query(AutomationRun)
        .order_by(AutomationRun.started_at.desc())
        .limit(limit)
        .all()
    )


@router.post("/trigger-discovery")
def trigger_discovery(
    background_tasks: BackgroundTasks,
    sync: bool = Query(default=False),
    _: User = Depends(require_roles("admin", "recruiter")),
    db: Session = Depends(get_db),
):
    if sync:
        run = run_job_discovery(db)
        return {"message": "Job discovery completed", "run_id": run.id, "status": run.status}
    background_tasks.add_task(_bg_discovery)
    return {"message": "Job discovery started in background"}


@router.post("/trigger-alerts")
def trigger_alerts(
    background_tasks: BackgroundTasks,
    sync: bool = Query(default=False),
    _: User = Depends(require_roles("admin", "recruiter")),
    db: Session = Depends(get_db),
):
    if sync:
        run = dispatch_job_alerts(db)
        rem_run = dispatch_application_reminders(db)
        return {
            "message": "Alerts and reminders dispatched",
            "alerts_created": run.items_created,
            "reminders_created": rem_run.items_created,
        }
    background_tasks.add_task(_bg_alerts)
    return {"message": "Alert dispatch scheduled in background"}


@router.get("/sources", response_model=list[JobSourceOut])
def list_job_sources(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return db.query(JobSource).order_by(JobSource.id.asc()).all()


@router.patch("/sources/{source_id}", response_model=JobSourceOut)
def update_job_source(
    source_id: int,
    payload: JobSourceUpdate,
    _: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    src = db.query(JobSource).filter(JobSource.id == source_id).first()
    if not src:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job source not found")
    if payload.is_enabled is not None:
        src.is_enabled = payload.is_enabled
    if payload.config_json is not None:
        src.config_json = payload.config_json
    db.commit()
    db.refresh(src)
    return src
