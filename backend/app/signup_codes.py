"""One-time codes that show the person signing up can read that inbox."""

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app import mailer
from app.config import get_settings
from app.errors import ApiError
from app.models import EmailCode, now


def _hash(email: str, code: str) -> str:
    key = get_settings().jwt_secret.encode()
    return hmac.new(key, f"{email}:{code}".encode(), hashlib.sha256).hexdigest()


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)  # SQLite


def send(session: Session, email: str) -> None:
    """Limits stop this being used to flood an inbox or use up the email quota."""
    settings = get_settings()
    current = now()
    row = session.get(EmailCode, email)
    if row and current - _aware(row.sent_at) < timedelta(seconds=settings.code_resend_seconds):
        raise ApiError(429, "TOO_SOON", "A code was just sent. Wait a minute before asking again.")

    in_window = row is not None and current - _aware(row.window_start) < timedelta(hours=1)
    if in_window and row.sends >= settings.code_sends_per_hour:
        raise ApiError(429, "TOO_MANY_CODES", "Too many codes for this email. Try again in an hour.")
    today = session.scalar(
        select(func.coalesce(func.sum(EmailCode.sends), 0)).where(EmailCode.sent_at > current - timedelta(days=1))
    )
    if today >= settings.email_daily_cap:
        raise ApiError(429, "EMAIL_LIMIT", "Sign-ups are full for today. Please try again tomorrow.")

    code = f"{secrets.randbelow(1_000_000):06d}"
    mailer.send_code(email, code)  # record it only if it was sent

    if row is None:
        row = EmailCode(email=email)
        session.add(row)
    row.code_hash = _hash(email, code)
    row.expires_at = current + timedelta(minutes=settings.code_expire_minutes)
    row.attempts = 0
    row.sends = row.sends + 1 if in_window else 1
    row.window_start = row.window_start if in_window else current
    row.sent_at = current
    session.commit()


def check(session: Session, email: str, code: str) -> None:
    """Raise unless the code is right. The caller deletes it once the account exists."""
    settings = get_settings()
    wrong = ApiError(403, "BAD_CODE", "That code is wrong or has expired.")
    # Count the attempt first, in one statement, so parallel guesses cannot slip past.
    counted = session.execute(
        update(EmailCode)
        .where(EmailCode.email == email, EmailCode.attempts < settings.code_max_attempts)
        .values(attempts=EmailCode.attempts + 1)
    )
    session.commit()
    if counted.rowcount != 1:
        raise wrong
    row = session.get(EmailCode, email, populate_existing=True)
    if now() > _aware(row.expires_at) or not hmac.compare_digest(row.code_hash, _hash(email, code.strip())):
        raise wrong
