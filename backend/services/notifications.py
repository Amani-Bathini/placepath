"""
PlacePath - Notification Service
Manages automated alert generation for approaching deadlines, application status progressions,
and missing-skill recommendations.
"""

from datetime import datetime, timezone, timedelta
from typing import List
from app.extensions import db
from app.models import Notification, Opportunity, Application, User


def create_notification(
    user_id: int,
    title: str,
    message: str,
    notification_type: str = "status_update",
    action_url: str = None,
) -> Notification:
    """Helper to create and persist a notification."""
    notif = Notification(
        user_id=user_id,
        title=title,
        message=message,
        notification_type=notification_type,
        action_url=action_url,
    )
    db.session.add(notif)
    db.session.commit()
    return notif


def check_and_generate_deadline_alerts(student_user_id: int) -> int:
    """
    Scans open opportunities and dispatches alerts for opportunities
    whose application deadlines expire within the next 10 days.
    """
    now = datetime.now(timezone.utc)
    cutoff = now + timedelta(days=10)

    impending_opps = Opportunity.query.filter(
        Opportunity.status == "open",
    ).all()

    alerts_created = 0
    for opp in impending_opps:
        deadline = opp.application_deadline
        if deadline is None:
            continue
        if deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=timezone.utc)

        if now <= deadline <= cutoff:
            existing = Notification.query.filter(
                Notification.user_id == student_user_id,
                Notification.notification_type == "deadline_alert",
                Notification.title.contains(opp.company_name),
            ).first()

            if not existing:
                days_left = max(0, (deadline - now).days)
                create_notification(
                    user_id=student_user_id,
                    title=f"Application Deadline: {opp.company_name}",
                    message=f"Drive for '{opp.title}' closes in {days_left} day(s). Check your skill readiness and apply now!",
                    notification_type="deadline_alert",
                    action_url=f"/opportunities",
                )
                alerts_created += 1

    return alerts_created
