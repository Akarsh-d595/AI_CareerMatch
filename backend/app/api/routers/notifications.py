import secrets

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models import Notification, NotificationPreference, User
from app.db.session import get_db
from app.schemas.notification import (
    NotificationOut,
    NotificationPreferenceOut,
    NotificationPreferenceUpdate,
)

router = APIRouter(prefix="/notifications", tags=["Notifications"])


def _get_or_create_prefs(db: Session, user_id: int) -> NotificationPreference:
    pref = db.query(NotificationPreference).filter(NotificationPreference.user_id == user_id).first()
    if not pref:
        pref = NotificationPreference(
            user_id=user_id,
            alerts_enabled=True,
            email_enabled=False,
            frequency="daily",
            min_match_score=60.0,
            reminders_enabled=True,
            unsubscribe_token=secrets.token_urlsafe(24),
        )
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return pref


@router.get("", response_model=list[NotificationOut])
def list_notifications(
    unread_only: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Notification).filter(Notification.user_id == current_user.id)
    if unread_only:
        q = q.filter(Notification.is_read == False)  # noqa: E712
    return q.order_by(Notification.created_at.desc()).limit(100).all()


@router.patch("/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notif or notif.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    notif.is_read = True
    db.commit()
    db.refresh(notif)
    return notif


@router.post("/read-all")
def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(Notification).filter(
        Notification.user_id == current_user.id,
        Notification.is_read == False,  # noqa: E712
    ).update({"is_read": True})
    db.commit()
    return {"message": "All notifications marked as read"}


@router.get("/preferences", response_model=NotificationPreferenceOut)
def get_preferences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _get_or_create_prefs(db, current_user.id)


@router.patch("/preferences", response_model=NotificationPreferenceOut)
def update_preferences(
    payload: NotificationPreferenceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pref = _get_or_create_prefs(db, current_user.id)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(pref, k, v)
    db.commit()
    db.refresh(pref)
    return pref


@router.post("/unsubscribe")
def unsubscribe_via_token(
    token: str = Query(...),
    db: Session = Depends(get_db),
):
    pref = (
        db.query(NotificationPreference)
        .filter(NotificationPreference.unsubscribe_token == token)
        .first()
    )
    if not pref:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid unsubscribe token")
    pref.alerts_enabled = False
    pref.email_enabled = False
    db.commit()
    return {"message": "You have been unsubscribed from job alert notifications."}
