"""Send the daily email via Gmail SMTP using an App Password."""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from used_car_emailer.config import EmailConfig

logger = logging.getLogger(__name__)


class EmailConfigError(RuntimeError):
    """Raised when required SMTP credentials are missing."""


def send_email(
    subject: str,
    text_body: str,
    html_body: str,
    cfg: EmailConfig,
) -> None:
    if not cfg.smtp_user or not cfg.smtp_password:
        raise EmailConfigError(
            "GMAIL_USER and GMAIL_APP_PASSWORD environment variables must be set."
        )
    if not cfg.recipient:
        raise EmailConfigError("RECIPIENT_EMAIL is not set.")

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{cfg.sender_name} <{cfg.smtp_user}>"
    msg["To"] = cfg.recipient
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")

    logger.info("Connecting to %s:%s", cfg.smtp_host, cfg.smtp_port)
    with smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=30) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()
        smtp.login(cfg.smtp_user, cfg.smtp_password)
        smtp.send_message(msg)
    logger.info("Email sent to %s", cfg.recipient)
