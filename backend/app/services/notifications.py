from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
import smtplib

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.models import (
    AutomationRun,
    CandidateJobMatch,
    CandidateProfile,
    JobListing,
    Notification,
    NotificationPreference,
    SavedJob,
    User,
)

logger = get_logger("notifications")


def send_email(recipient_email: str, subject: str, body_text: str, body_html: str | None = None) -> tuple[bool, str]:
    """Send email via configured provider (console, smtp, or resend)."""
    settings = get_settings()
    provider = (settings.EMAIL_PROVIDER or "console").lower()

    if provider == "console":
        logger.info("Email notification prepared (console mode): subject='%s'", subject)
        return True, "logged_console"

    if provider == "resend":
        if not settings.RESEND_API_KEY:
            return False, "resend_api_key_missing"
        try:
            resp = httpx.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {settings.RESEND_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": settings.EMAIL_FROM,
                    "to": [recipient_email],
                    "subject": subject,
                    "text": body_text,
                    "html": body_html or f"<pre>{body_text}</pre>",
                },
                timeout=15.0,
            )
            if resp.status_code in {200, 201}:
                return True, "sent_resend"
            return False, f"resend_error_{resp.status_code}"
        except Exception as exc:
            return False, f"resend_exception: {exc}"

    if provider == "smtp":
        if not settings.SMTP_HOST:
            return False, "smtp_host_missing"
        try:
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = settings.EMAIL_FROM
            msg["To"] = recipient_email
            msg.set_content(body_text)
            if body_html:
                msg.add_alternative(body_html, subtype="html")

            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
                if settings.SMTP_USE_TLS:
                    server.starttls()
                if settings.SMTP_USER and settings.SMTP_PASSWORD:
                    server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.send_message(msg)
            return True, "sent_smtp"
        except Exception as exc:
            return False, f"smtp_exception: {exc}"

    return False, f"unknown_email_provider:{provider}"


def dispatch_job_alerts(db: Session) -> AutomationRun:
    """Create in-app and optional email alerts for new high-matching jobs without duplicates."""
    now = datetime.now(timezone.utc)
    run = AutomationRun(job_name="job_alerts", status="running", started_at=now)
    db.add(run)
    db.commit()
    db.refresh(run)

    settings = get_settings()
    processed = 0
    created = 0
    try:
        prefs = (
            db.query(NotificationPreference)
            .filter(NotificationPreference.alerts_enabled == True)  # noqa: E712
            .all()
        )
        for pref in prefs:
            processed += 1
            if pref.last_digest_sent_at:
                last_sent = pref.last_digest_sent_at
                if last_sent.tzinfo is None:
                    last_sent = last_sent.replace(tzinfo=timezone.utc)
                min_gap = timedelta(days=7 if pref.frequency == "weekly" else 1)
                if now - last_sent < min_gap:
                    continue

            user = db.query(User).filter(User.id == pref.user_id, User.is_active == True).first()  # noqa: E712
            if not user:
                continue
            cand = db.query(CandidateProfile).filter(CandidateProfile.user_id == user.id).first()
            if not cand:
                continue

            matches = (
                db.query(CandidateJobMatch)
                .filter(
                    CandidateJobMatch.candidate_id == cand.id,
                    CandidateJobMatch.job_listing_id.isnot(None),
                    CandidateJobMatch.is_hidden == False,  # noqa: E712
                    CandidateJobMatch.overall_score >= pref.min_match_score,
                )
                .order_by(CandidateJobMatch.overall_score.desc())
                .limit(10)
                .all()
            )

            existing_job_ids = {
                n.job_listing_id
                for n in db.query(Notification)
                .filter(
                    Notification.user_id == user.id,
                    Notification.notification_type == "job_alert",
                    Notification.job_listing_id.isnot(None),
                )
                .all()
            }

            new_lines: list[str] = []
            for m in matches:
                if m.job_listing_id in existing_job_ids:
                    continue
                listing = db.query(JobListing).filter(JobListing.id == m.job_listing_id).first()
                if not listing or listing.is_expired:
                    continue
                notif = Notification(
                    user_id=user.id,
                    title=f"Job Match ({round(m.overall_score)}%): {listing.title}",
                    message=(
                        f"{listing.company} ({listing.location}, {listing.work_mode}) matches "
                        f"{round(m.overall_score)}% of your profile. {m.explanation}"
                    ),
                    notification_type="job_alert",
                    job_listing_id=listing.id,
                    match_score=m.overall_score,
                    application_url=listing.application_url,
                )
                db.add(notif)
                created += 1
                new_lines.append(
                    f"- {listing.title} at {listing.company} | Match: {round(m.overall_score)}% | Apply: {listing.application_url}"
                )

            if new_lines and pref.email_enabled:
                unsub_url = f"{settings.FRONTEND_URL}/notifications?unsubscribe={pref.unsubscribe_token}"
                body = (
                    f"Hi {user.full_name},\n\n"
                    f"New jobs matched your profile (>= {pref.min_match_score:.0f}% compatibility):\n\n"
                    + "\n".join(new_lines)
                    + f"\n\nManage preferences or unsubscribe: {unsub_url}\n"
                )
                ok, email_status = send_email(
                    user.email,
                    f"AI CareerMatch: {len(new_lines)} New Job Recommendations",
                    body,
                )
                if ok:
                    pref.last_digest_sent_at = now
                logger.info("Alert email status for user_id=%s: %s", user.id, email_status)

        run.status = "success"
        run.finished_at = datetime.now(timezone.utc)
        run.items_processed = processed
        run.items_created = created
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


def dispatch_application_reminders(db: Session) -> AutomationRun:
    """Send opted-in reminders for saved jobs whose reminder_at timestamp has arrived."""
    now = datetime.now(timezone.utc)
    run = AutomationRun(job_name="application_reminders", status="running", started_at=now)
    db.add(run)
    db.commit()
    db.refresh(run)

    processed = 0
    created = 0
    try:
        due = (
            db.query(SavedJob)
            .filter(
                SavedJob.reminder_at.isnot(None),
                SavedJob.reminder_at <= now,
                SavedJob.reminder_sent == False,  # noqa: E712
            )
            .all()
        )
        for saved in due:
            processed += 1
            pref = db.query(NotificationPreference).filter(NotificationPreference.user_id == saved.user_id).first()
            if not pref or not pref.reminders_enabled:
                continue
            listing = db.query(JobListing).filter(JobListing.id == saved.job_listing_id).first()
            if not listing:
                continue

            notif = Notification(
                user_id=saved.user_id,
                title=f"Application Reminder: {listing.title}",
                message=f"Reminder to review and apply for {listing.title} at {listing.company}.",
                notification_type="reminder",
                job_listing_id=listing.id,
                application_url=listing.application_url,
            )
            if pref.email_enabled:
                user = db.query(User).filter(User.id == saved.user_id).first()
                if user:
                    ok, st = send_email(
                        user.email,
                        f"Reminder: Apply for {listing.title} at {listing.company}",
                        f"You asked to be reminded about {listing.title} at {listing.company}.\nLink: {listing.application_url}",
                    )
                    notif.email_sent = ok
                    notif.email_status = st
            db.add(notif)
            saved.reminder_sent = True
            created += 1

        run.status = "success"
        run.finished_at = datetime.now(timezone.utc)
        run.items_processed = processed
        run.items_created = created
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
