"""Choose which ads a reviewer compares (spec section 5)."""

import random

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.errors import ApiError
from app.models import Ad, Task, TaskItem, User


def seen_sets(session: Session, user: User) -> list[frozenset[int]]:
    """Ad sets of this reviewer's finished tasks, newest first."""
    query = (
        select(Task.id, TaskItem.ad_id)
        .join(TaskItem, TaskItem.task_id == Task.id)
        .where(Task.reviewer_id == user.id, Task.submitted_at.is_not(None))
        .order_by(Task.id.desc())
    )
    sets: dict[int, set[int]] = {}
    for task_id, ad_id in session.execute(query):
        sets.setdefault(task_id, set()).add(ad_id)
    return [frozenset(ads) for ads in sets.values()]


def comparison_counts(session: Session) -> dict[int, int]:
    query = (
        select(TaskItem.ad_id, func.count())
        .join(Task, Task.id == TaskItem.task_id)
        .where(Task.is_valid.is_(True))
        .group_by(TaskItem.ad_id)
    )
    return dict(session.execute(query).all())


def choose(session: Session, user: User, size: int, rng: random.Random | None = None) -> tuple[list[Ad], bool]:
    """Return (ads in display order, whether a gold ad is included)."""
    rng = rng or random.Random()
    settings = get_settings()
    history = seen_sets(session, user)
    recent = set().union(*history[: settings.recent_tasks_excluded])
    live = session.scalars(select(Ad).where(Ad.status == "live", Ad.owner_id != user.id)).all()
    eligible = [ad for ad in live if ad.id not in recent]
    pool = [ad for ad in eligible if not ad.is_gold_bad]
    gold = [ad for ad in eligible if ad.is_gold_bad]

    use_gold = bool(gold) and rng.random() < settings.gold_rate
    needed = size - use_gold
    # Ads already on the feed carry visible votes, so they are only used to make up numbers.
    unseen = [ad for ad in pool if ad.feed_at is None]
    if len(unseen) >= needed:
        pool = unseen
    if len(pool) < needed:
        raise ApiError(409, "NOT_ENOUGH_ADS", "There are not enough new ads to review yet. Try again later.")

    counts = comparison_counts(session)
    rng.shuffle(pool)
    pool.sort(key=lambda ad: counts.get(ad.id, 0))  # stable, so ties stay random
    # Start from the least-compared ad so small categories are not starved.
    anchor = pool[0]
    same = [ad for ad in pool if ad.category == anchor.category]
    chosen = (same if len(same) >= needed else pool)[:needed]

    if use_gold:
        chosen.append(rng.choice(gold))
    if frozenset(ad.id for ad in chosen) in history:
        spare = [ad for ad in pool if ad not in chosen]
        if not spare:
            raise ApiError(409, "NOT_ENOUGH_ADS", "You have reviewed every available set. Try again later.")
        chosen[rng.randrange(needed)] = rng.choice(spare)
    rng.shuffle(chosen)
    return chosen, use_gold
