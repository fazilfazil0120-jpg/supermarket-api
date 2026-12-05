from email.message import EmailMessage
from email.utils import formataddr
import smtplib

from fastapi import HTTPException, status

from app.config import settings


def send_email_smtp(
    to_email: str,
    subject: str,
    body: str,
    html_body: str | None = None,
) -> None:
    """Send an email using the configured SMTP server (Gmail TLS by default)."""
    if not settings.smtp_username or not settings.smtp_password:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="SMTP is not configured. Set SMTP_USERNAME and SMTP_PASSWORD in .env.",
        )

    from_email = settings.smtp_from_email or settings.smtp_username
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = formataddr((settings.smtp_from_name, from_email))
    message["To"] = to_email
    message.set_content(body)

    if html_body:
        message.add_alternative(html_body, subtype="html")

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as server:
            if settings.smtp_use_tls:
                server.starttls()
            server.login(settings.smtp_username, settings.smtp_password)
            server.send_message(message)
    except smtplib.SMTPAuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="SMTP authentication failed. For Gmail, verify your App Password in .env.",
        ) from exc
    except (smtplib.SMTPException, OSError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to send email via SMTP: {exc}",
        ) from exc
