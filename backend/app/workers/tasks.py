"""Celery background tasks.

This module contains background task definitions with retry policies and error handling.
Tasks use the @celery_app.task decorator with bind=True for access to task context.
"""
import logging
import time
from datetime import datetime
from typing import Any

from sqlmodel import select, update

from app.core.db import engine
from app.models import InvitationStatus, UserInvitation
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3, name="app.workers.tasks.sample_task")
def sample_task(self, param1: str, param2: int) -> dict[str, Any]:
    """Sample background task demonstrating Celery functionality.

    This task simulates processing work and demonstrates:
    - Task binding for retry access
    - Exponential backoff retry policy
    - Result serialization

    Args:
        self: Task instance (available because bind=True)
        param1: Sample string parameter
        param2: Sample integer parameter

    Returns:
        dict: Task result with status and data

    Raises:
        Exception: On failure, triggers retry with exponential backoff
    """
    try:
        # Simulate some work
        time.sleep(2)

        result = {
            "status": "success",
            "message": f"Processed task with param1='{param1}' and param2={param2}",
            "task_id": self.request.id,
            "retries": self.request.retries,
        }

        return result

    except Exception as exc:
        # Exponential backoff: 60s, 120s, 240s
        countdown = 60 * (2**self.request.retries)
        raise self.retry(exc=exc, countdown=countdown)


@celery_app.task(
    bind=True, max_retries=3, name="app.workers.tasks.mark_expired_invitations"
)
def mark_expired_invitations(self) -> dict[str, Any]:
    """Mark pending invitations as expired if past expiration date.

    This task runs daily (configured in celery_app beat schedule) to automatically
    expire invitations that have passed their 7-day validity period.

    Returns:
        dict: Task result with count of expired invitations

    Raises:
        Exception: On failure, triggers retry with exponential backoff
    """
    try:
        from sqlmodel import Session

        logger.info("Starting task: mark_expired_invitations")

        # Use synchronous session for Celery task
        with Session(engine) as session:
            # Find all pending invitations that have expired
            now = datetime.utcnow()

            # Update all expired pending invitations
            statement = (
                update(UserInvitation)
                .where(
                    UserInvitation.status == InvitationStatus.PENDING,
                    UserInvitation.expires_at < now,
                )
                .values(status=InvitationStatus.EXPIRED)
            )

            result = session.execute(statement)
            session.commit()

            expired_count = result.rowcount or 0

            logger.info(f"Marked {expired_count} invitations as expired")

            return {
                "status": "success",
                "expired_count": expired_count,
                "timestamp": now.isoformat(),
                "task_id": self.request.id,
            }

    except Exception as exc:
        logger.error(f"Error marking expired invitations: {str(exc)}", exc_info=True)
        # Exponential backoff: 60s, 120s, 240s
        countdown = 60 * (2**self.request.retries)
        raise self.retry(exc=exc, countdown=countdown)


@celery_app.task(
    bind=True, max_retries=3, name="app.workers.tasks.send_invitation_email_task"
)
def send_invitation_email_task(
    self, to_email: str, inviter_name: str, role: str, token: str
) -> dict[str, Any]:
    """Send invitation email asynchronously via Celery.

    This task queues invitation emails for async delivery, preventing
    API response delays from email service latency.

    Args:
        self: Task instance (available because bind=True)
        to_email: Email address of the invitee
        inviter_name: Name of the person who sent the invitation
        role: Role assigned to the invitee (manager, analyst, viewer)
        token: Unique invitation token for signup link

    Returns:
        dict: Task result with delivery status

    Raises:
        Exception: On failure, triggers retry with exponential backoff
    """
    try:
        from app.core.config import settings
        from app.utils import render_email_template, send_email

        logger.info(f"Sending invitation email to {to_email}")

        project_name = settings.PROJECT_NAME
        subject = f"{inviter_name} invited you to join {project_name}"

        # Build signup link with invitation token
        link = f"{settings.FRONTEND_HOST}/register?invitation_token={token}"

        # Capitalize role for display
        role_display = role.capitalize()

        html_content = render_email_template(
            template_name="invitation.html",
            context={
                "project_name": project_name,
                "inviter_name": inviter_name,
                "role": role_display,
                "link": link,
            },
        )

        send_email(email_to=to_email, subject=subject, html_content=html_content)

        logger.info(f"Successfully sent invitation email to {to_email}")

        return {
            "status": "success",
            "to_email": to_email,
            "task_id": self.request.id,
            "retries": self.request.retries,
        }

    except Exception as exc:
        logger.error(
            f"Error sending invitation email to {to_email}: {str(exc)}", exc_info=True
        )
        # Exponential backoff: 60s, 120s, 240s
        countdown = 60 * (2**self.request.retries)
        raise self.retry(exc=exc, countdown=countdown)
