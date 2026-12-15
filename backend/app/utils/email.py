import logging
import smtplib
from email.message import EmailMessage
from typing import Optional

from app.config import get_settings

logger = logging.getLogger(__name__)


def send_welcome_email(
    *,
    to_email: str,
    full_name: str,
    department_name: Optional[str] = None,
) -> bool:
    """Send a welcome email via SMTP if SMTP settings are configured."""
    settings = get_settings()
    if not (settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD):
        logger.info("SMTP not configured; relying on Supabase Auth signup email for %s", to_email)
        return False

    from_addr = settings.SMTP_FROM_EMAIL or settings.SMTP_USER
    dept_line = f"Department: {department_name}\n" if department_name else ""

    msg = EmailMessage()
    msg["Subject"] = "Welcome to Z-Brain — Your Employee Account is Ready"
    msg["From"] = from_addr
    msg["To"] = to_email
    msg.set_content(
        f"Hello {full_name},\n\n"
        f"Welcome to Z-Brain (Z-Tech Solutions Pvt. Ltd.)!\n"
        f"{dept_line}"
        f"You can sign in at: {settings.FRONTEND_URL}/login\n\n"
        f"Regards,\nZ-Brain Team"
    )

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
        logger.info("Welcome email sent to %s", to_email)
        return True
    except Exception as exc:
        logger.warning("Failed to send SMTP welcome email to %s: %s", to_email, exc)
        return False
