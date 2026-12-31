"""The daily review: what is left today, the streak, and the lock on the rest of the app."""

from collections import Counter
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import task_sets
from app.config import get_settings
from app.db import get_session
from app.errors import ApiError
from app.models import Task, User, now
from app.security import current_user


def zone() -> ZoneInfo:
    return ZoneInfo(get_settings().daily_timezone)


def local_day(moment: datetime) -> date:
    if moment.tzinfo is None:  # SQLite drops the time zone
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(zone()).date()


def day_start() -> datetime:
    """Today's local midnight, in UTC like the stored times."""
    midnight = now().astimezone(zone()).replace(hour=0, minute=0, second=0, microsecond=0)
    return midnight.astimezone(timezone.utc)


def rounds_by_day(session: Session, user: User) -> Counter:
    query = select(Task.submitted_at).where(Task.reviewer_id == user.id, Task.is_valid.is_(True))
    return Counter(local_day(moment) for moment in session.scalars(query))


def streak(days: Counter, needed: int) -> int:
    """Days in a row with the daily done. Today still being open does not break it."""
    day = local_day(now())
    if days[day] < needed:
        day -= timedelta(days=1)
    count = 0
    while days[day] >= needed:
        count, day = count + 1, day - timedelta(days=1)
    return count


def next_size(rounds_today: int) -> int:
    sizes = get_settings().round_sizes
    return sizes[rounds_today % len(sizes)]


def status(session: Session, user: User) -> dict:
    settings = get_settings()
    sizes = settings.round_sizes
    days = rounds_by_day(session, user)
    today = days[local_day(now())]
    done = today >= len(sizes)
    blocked = False
    if not done:
        try:
            task_sets.choose(session, user, next_size(today))
        except ApiError:  # nobody is locked out because there is nothing left to show them
            blocked = True
    return {
        "done": done,
        "blocked": blocked,
        "locked": settings.daily_required and user.role != "admin" and not (done or blocked),
        "rounds_today": today,
        "round_sizes": sizes,
        "next_size": next_size(today),
        "streak": streak(days, len(sizes)),
    }


def require_daily(user: User = Depends(current_user), session: Session = Depends(get_session)) -> User:
    if status(session, user)["locked"]:
        raise ApiError(403, "DAILY_REQUIRED", "Finish today's daily review first.")
    return user
