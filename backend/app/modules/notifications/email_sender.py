import asyncio
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import structlog

logger = structlog.get_logger()


async def send_email(
    *,
    smtp_host: str,
    smtp_port: int,
    smtp_user: str | None,
    smtp_password: str | None,
    use_tls: bool,
    from_email: str,
    to_emails: list[str],
    subject: str,
    body_html: str,
) -> bool:
    def _send():
        msg = MIMEMultipart("alternative")
        msg["From"] = from_email
        msg["To"] = ", ".join(to_emails)
        msg["Subject"] = subject
        msg.attach(MIMEText(body_html, "html", "utf-8"))

        if use_tls:
            server = smtplib.SMTP(smtp_host, smtp_port, timeout=15)
            server.starttls()
        else:
            server = smtplib.SMTP(smtp_host, smtp_port, timeout=15)

        try:
            if smtp_user and smtp_password:
                server.login(smtp_user, smtp_password)
            server.sendmail(from_email, to_emails, msg.as_string())
        finally:
            server.quit()

    try:
        await asyncio.to_thread(_send)
        logger.info("email_sent", to=to_emails, subject=subject)
        return True
    except Exception:
        logger.exception("email_send_failed", to=to_emails, subject=subject)
        return False
