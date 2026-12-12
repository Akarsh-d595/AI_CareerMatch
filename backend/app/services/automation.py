from datetime import datetime, timezone
from typing import Optional

from apscheduler.schedulers.background import BackgroundScheduler

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.models import AutomationRun
from app.db.session import SessionLocal
from app.services.job_discovery.service import run_job_discovery
from app.services.notifications import dispatch_application_reminders, dispatch_job_alerts

logger = get_logger("automation")

_scheduler: Optional[BackgroundScheduler] = None


def _run_discovery_job() -> None:
    db = SessionLocal()
    try:
        run_job_discovery(db)
    finally:
        db.close()


def _run_alerts_job() -> None:
    db = SessionLocal()
    try:
        dispatch_job_alerts(db)
    finally:
        db.close()


def _run_reminders_job() -> None:
    db = SessionLocal()
    try:
        dispatch_application_reminders(db)
    finally:
        db.close()


def start_scheduler() -> None:
    global _scheduler
    settings = get_settings()
    if not settings.ENABLE_SCHEDULER:
        logger.info("Background scheduler disabled via configuration.")
        return
    if _scheduler and _scheduler.running:
        return

    _scheduler = BackgroundScheduler(timezone="UTC")
    _scheduler.add_job(
        _run_discovery_job,
        "interval",
        minutes=settings.JOB_DISCOVERY_INTERVAL_MINUTES,
        id="job_discovery",
        replace_existing=True,
    )
    _scheduler.add_job(
        _run_alerts_job,
        "interval",
        minutes=settings.ALERT_DISPATCH_INTERVAL_MINUTES,
        id="job_alerts",
        replace_existing=True,
    )
    _scheduler.add_job(
        _run_reminders_job,
        "interval",
        minutes=settings.REMINDER_CHECK_INTERVAL_MINUTES,
        id="application_reminders",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("APScheduler background automation started.")


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("APScheduler background automation stopped.")
    _scheduler = None


def get_scheduler_status(db) -> dict:
    jobs_info = []
    if _scheduler and _scheduler.running:
        for job in _scheduler.get_jobs():
            jobs_info.append(
                {
                    "id": job.id,
                    "next_run_at": job.next_run_time.isoformat() if job.next_run_time else None,
                }
            )

    recent_runs = (
        db.query(AutomationRun)
        .order_by(AutomationRun.started_at.desc())
        .limit(10)
        .all()
    )
    last_by_job: dict[str, dict] = {}
    for r in recent_runs:
        if r.job_name not in last_by_job:
            last_by_job[r.job_name] = {
                "status": r.status,
                "started_at": r.started_at.isoformat() if r.started_at else None,
                "finished_at": r.finished_at.isoformat() if r.finished_at else None,
                "items_processed": r.items_processed,
                "items_created": r.items_created,
                "error_message": r.error_message,
            }

    return {
        "scheduler_running": bool(_scheduler and _scheduler.running),
        "scheduled_jobs": jobs_info,
        "last_runs": last_by_job,
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }
