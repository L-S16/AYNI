import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import jwt
from jinja2 import Template
from jwt.exceptions import InvalidTokenError
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

from app.core import security
from app.core.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class EmailData:
    html_content: str
    subject: str


def render_email_template(*, template_name: str, context: dict[str, Any]) -> str:
    template_str = (
        Path(__file__).parent / "email-templates" / "build" / template_name
    ).read_text()
    html_content = Template(template_str).render(context)
    return html_content


def send_email(
    *,
    email_to: str,
    subject: str = "",
    html_content: str = "",
) -> None:
    """
    Send email via configured provider (console or SendGrid)

    In console mode (local development), emails are printed to stdout
    In sendgrid mode (production), emails are sent via SendGrid API
    """
    # Validate EMAIL_PROVIDER first
    if settings.EMAIL_PROVIDER not in ["console", "sendgrid"]:
        error_msg = f"Invalid EMAIL_PROVIDER: {settings.EMAIL_PROVIDER}. Must be 'console' or 'sendgrid'"
        logger.error(error_msg)
        raise ValueError(error_msg)

    # Check if emails are enabled for the configured provider
    if not settings.emails_enabled:
        raise AssertionError("no provided configuration for email variables")

    if settings.EMAIL_PROVIDER == "console":
        # Console mode: Print email to stdout (local development)
        print("\n" + "=" * 70)
        print(f"[LOCAL DEV EMAIL] {subject}")
        print("=" * 70)
        print(f"To: {email_to}")
        print(f"From: {settings.EMAILS_FROM_NAME} <{settings.EMAILS_FROM_EMAIL}>")
        print(f"Subject: {subject}")
        print("-" * 70)

        # Extract link from HTML if it's a password reset or verification email
        if "reset-password" in html_content or "verify" in html_content:
            # Simple extraction of the link
            import re

            link_match = re.search(
                r'href="([^"]*(?:reset-password|verify)[^"]*)"', html_content
            )
            if link_match:
                link = link_match.group(1)
                print(f"Link: {link}")
            else:
                # Show first 500 chars of HTML content as fallback
                print(f"Content preview: {html_content[:500]}...")
        else:
            print(f"Content preview: {html_content[:500]}...")

        print("=" * 70 + "\n")
        logger.info(f"[console] Email printed to console for {email_to}")

    elif settings.EMAIL_PROVIDER == "sendgrid":
        # SendGrid mode: Send actual email (production)
        if not settings.SENDGRID_API_KEY:
            error_msg = (
                "EMAIL_PROVIDER is 'sendgrid' but SENDGRID_API_KEY is not configured"
            )
            logger.error(error_msg)
            raise RuntimeError(error_msg)

        try:
            message = Mail(
                from_email=f"{settings.EMAILS_FROM_NAME} <{settings.EMAILS_FROM_EMAIL}>",
                to_emails=email_to,
                subject=subject,
                html_content=html_content,
            )
            sg = SendGridAPIClient(settings.SENDGRID_API_KEY)
            response = sg.send(message)
            logger.info(
                f"[sendgrid] Email sent successfully to {email_to}: "
                f"status_code={response.status_code}, "
                f"message_id={response.headers.get('X-Message-Id', 'N/A')}"
            )
        except Exception as e:
            error_msg = f"Failed to send email via SendGrid to {email_to}: {str(e)}"
            logger.error(error_msg)
            raise RuntimeError(error_msg)


def generate_test_email(email_to: str) -> EmailData:
    project_name = settings.PROJECT_NAME
    subject = f"{project_name} - Test email"
    html_content = render_email_template(
        template_name="test_email.html",
        context={"project_name": settings.PROJECT_NAME, "email": email_to},
    )
    return EmailData(html_content=html_content, subject=subject)


def generate_reset_password_email(email_to: str, email: str, token: str) -> EmailData:
    project_name = settings.PROJECT_NAME
    subject = f"{project_name} - Password recovery for user {email}"
    link = f"{settings.FRONTEND_HOST}/reset-password?token={token}"
    html_content = render_email_template(
        template_name="reset_password.html",
        context={
            "project_name": settings.PROJECT_NAME,
            "username": email,
            "email": email_to,
            "valid_hours": settings.EMAIL_RESET_TOKEN_EXPIRE_HOURS,
            "link": link,
        },
    )
    return EmailData(html_content=html_content, subject=subject)


def generate_new_account_email(
    email_to: str, username: str, password: str
) -> EmailData:
    project_name = settings.PROJECT_NAME
    subject = f"{project_name} - New account for user {username}"
    html_content = render_email_template(
        template_name="new_account.html",
        context={
            "project_name": settings.PROJECT_NAME,
            "username": username,
            "password": password,
            "email": email_to,
            "link": settings.FRONTEND_HOST,
        },
    )
    return EmailData(html_content=html_content, subject=subject)


def generate_verification_email(email_to: str, token: str) -> EmailData:
    project_name = settings.PROJECT_NAME
    subject = f"{project_name} - Verify Your Email"
    link = f"{settings.FRONTEND_HOST}/auth/verify?token={token}"
    html_content = render_email_template(
        template_name="verify_email.html",
        context={
            "project_name": settings.PROJECT_NAME,
            "email": email_to,
            "link": link,
            "valid_hours": 24,
        },
    )
    return EmailData(html_content=html_content, subject=subject)


def generate_password_changed_email(email_to: str, username: str) -> EmailData:
    project_name = settings.PROJECT_NAME
    subject = f"{project_name} - Password Changed for user {username}"
    # Generate timestamp in user-friendly format
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    html_content = render_email_template(
        template_name="password_changed.html",
        context={
            "project_name": settings.PROJECT_NAME,
            "username": username,
            "email": email_to,
            "timestamp": timestamp,
        },
    )
    return EmailData(html_content=html_content, subject=subject)


def generate_password_reset_token(email: str) -> str:
    delta = timedelta(hours=settings.EMAIL_RESET_TOKEN_EXPIRE_HOURS)
    now = datetime.now(timezone.utc)
    expires = now + delta
    exp = expires.timestamp()
    encoded_jwt = jwt.encode(
        {"exp": exp, "nbf": now, "sub": email},
        settings.SECRET_KEY,
        algorithm=security.ALGORITHM,
    )
    return encoded_jwt


def verify_password_reset_token(token: str) -> str | None:
    try:
        decoded_token = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[security.ALGORITHM]
        )
        return str(decoded_token["sub"])
    except InvalidTokenError:
        return None


def send_invitation_email(
    *, to_email: str, inviter_name: str, role: str, token: str
) -> None:
    """
    Queue invitation email for async delivery via Celery.

    This function queues the email task instead of sending synchronously,
    preventing API response delays from email service latency.

    Args:
        to_email: Email address of the invitee
        inviter_name: Name of the person who sent the invitation
        role: Role assigned to the invitee (manager, analyst, viewer)
        token: Unique invitation token for signup link
    """
    from app.workers.tasks import send_invitation_email_task

    # Queue email task for async delivery
    send_invitation_email_task.delay(
        to_email=to_email, inviter_name=inviter_name, role=role, token=token
    )
