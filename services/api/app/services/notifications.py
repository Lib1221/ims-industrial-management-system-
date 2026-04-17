"""Optional SMTP alerts for critical alarms (configure via environment)."""

from __future__ import annotations

import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.config import settings

log = logging.getLogger(__name__)


def _recipient_list() -> list[str]:
    raw = settings.notify_emails.strip()
    if not raw:
        return []
    return [x.strip() for x in raw.split(",") if x.strip()]


def send_critical_alarm_notice(
    *,
    zone_slug: str,
    device_external_id: str,
    alarm_message: str,
    alarm_id: int,
) -> bool:
    """
    Send email if SMTP + notify_emails are configured.
    Returns True if send attempted successfully, False if skipped or failed (failure is logged).
    """
    recipients = _recipient_list()
    if not settings.smtp_host or not recipients:
        log.debug(
            "Critical alarm notify skipped (smtp_host=%s, recipients=%s)",
            bool(settings.smtp_host),
            len(recipients),
        )
        return False

    subject = f"[IMS CRITICAL] {zone_slug} · {device_external_id}"
    body = (
        f"Alarm ID: {alarm_id}\n"
        f"Zone: {zone_slug}\n"
        f"Device: {device_external_id}\n\n"
        f"{alarm_message}\n"
    )

    msg = MIMEMultipart()
    msg["Subject"] = subject
    msg["From"] = settings.smtp_from or settings.smtp_user or "ims@localhost"
    msg["To"] = ", ".join(recipients)
    msg.attach(MIMEText(body, "plain", "utf-8"))

    try:
        if settings.smtp_use_ssl:
            server = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=15)
        else:
            server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15)
            server.starttls()
        if settings.smtp_user and settings.smtp_password:
            server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(msg)
        server.quit()
        log.info("Sent critical alarm email for alarm_id=%s", alarm_id)
        return True
    except Exception:
        log.exception("Failed to send critical alarm email alarm_id=%s", alarm_id)
        return False
