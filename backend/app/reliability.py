"""Attention checks and reviewer weights (spec section 8B)."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Ad, Task, User


def gold_fails(session: Session, user: User) -> int:
    """Times this reviewer picked a broken ad as best since last being cleared."""
    query = (
        select(func.count())
        .select_from(Task)
        .join(Ad, Ad.id == Task.best_ad_id)
        .where(Task.reviewer_id == user.id, Ad.is_gold_bad.is_(True))
    )
    if user.gold_cleared_at:
        query = query.where(Task.submitted_at > user.gold_cleared_at)
    return session.scalar(query)


def is_paused(session: Session, user: User) -> bool:
    return gold_fails(session, user) >= get_settings().gold_fail_limit


def weight(agreed: int, pairs: int, gold_passed: int, gold_seen: int) -> float:
    """1.0 for a typical or new reviewer, lower for random-looking or check-failing ones."""
    settings = get_settings()
    prior, k = settings.weight_prior_agreement, settings.weight_prior_pairs
    # Shrunk towards the prior, so a few picks cannot swing the weight far.
    agreement = (agreed + prior * k) / (pairs + k)
    value = (agreement - 0.5) / (prior - 0.5)  # 50% agreement is pure chance
    value *= (gold_passed + 2) / (gold_seen + 2)
    return min(settings.weight_max, max(settings.weight_min, value))
