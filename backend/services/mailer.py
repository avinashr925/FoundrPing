"""Safe test-send mailer.

HARD CONSTRAINT: NEVER sends email to real founders. Test-send ONLY sends to
the user's own configured SMTP_TEST_TO_EMAIL address when SMTP env vars are set.
"""

import smtplib
from email.message import EmailMessage

from backend.config import (
    SMTP_FROM_EMAIL,
    SMTP_HOST,
    SMTP_PASS,
    SMTP_PORT,
    SMTP_TEST_TO_EMAIL,
    SMTP_USER,
)


def smtp_is_configured() -> bool:
    return bool(SMTP_HOST and SMTP_USER and SMTP_PASS and SMTP_TEST_TO_EMAIL)


def send_test_email_to_self(subject: str, body: str, founder_name: str, startup_name: str) -> tuple[bool, str]:
    """Sends a preview email ONLY to SMTP_TEST_TO_EMAIL. Fails gracefully if unset."""
    if not smtp_is_configured():
        return (
            False,
            "Test-send SMTP is disabled (set SMTP_HOST, SMTP_USER, SMTP_PASS, and SMTP_TEST_TO_EMAIL in .env to enable). Use 'Open in mail client' or 'Copy email' instead.",
        )

    msg = EmailMessage()
    msg["Subject"] = f"[FoundrPing Test Preview for {founder_name} @ {startup_name}] {subject}"
    msg["From"] = SMTP_FROM_EMAIL or SMTP_USER
    msg["To"] = SMTP_TEST_TO_EMAIL
    msg.set_content(
        "--- SAFE TEST PREVIEW (NOT SENT TO FOUNDER) ---\n"
        f"Target: {founder_name} ({startup_name})\n\n"
        f"{body}\n"
    )

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.send_message(msg)
        return True, f"Test preview sent to your configured address ({SMTP_TEST_TO_EMAIL})."
    except Exception as exc:
        return False, f"SMTP test-send failed: {type(exc).__name__}"
