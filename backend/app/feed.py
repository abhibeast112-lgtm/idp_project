"""The public feed. Ads arrive once enough people have judged them without seeing votes."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Ad, Comment, Task, TaskItem, User, Vote, now
from app.schemas import PostOut


def real_comparisons(session: Session, ad_ids: list[int]) -> dict[int, int]:
    """Valid review rounds each ad has been in, leaving out simulated ones."""
    query = (
        select(TaskItem.ad_id, func.count())
        .join(Task, Task.id == TaskItem.task_id)
        .where(TaskItem.ad_id.in_(ad_ids), Task.is_valid.is_(True), Task.is_synthetic.is_(False))
        .group_by(TaskItem.ad_id)
    )
    return dict(session.execute(query).all())


def promote(session: Session, ads: list[Ad]) -> None:
    """Move ads that have been compared enough onto the feed. The caller commits."""
    counts = real_comparisons(session, [ad.id for ad in ads])
    for ad in ads:
        if (ad.feed_at is None and ad.status == "live" and not ad.is_gold_bad
                and counts.get(ad.id, 0) >= get_settings().feed_min_comparisons):
            ad.feed_at = now()


def visible():
    return select(Ad, User).join(User, User.id == Ad.owner_id).where(
        Ad.status == "live", Ad.feed_at.is_not(None), Ad.is_gold_bad.is_(False))


def posts(session: Session, rows, viewer: User) -> list[PostOut]:
    """rows are (ad, owner) pairs."""
    ids = [ad.id for ad, _ in rows]
    votes = select(Vote.ad_id, Vote.value, func.count()).where(Vote.ad_id.in_(ids)).group_by(Vote.ad_id, Vote.value)
    totals = {(ad_id, value): count for ad_id, value, count in session.execute(votes)}
    mine = dict(session.execute(
        select(Vote.ad_id, Vote.value).where(Vote.ad_id.in_(ids), Vote.user_id == viewer.id)).all())
    comments = dict(session.execute(
        select(Comment.ad_id, func.count()).where(Comment.ad_id.in_(ids)).group_by(Comment.ad_id)).all())
    return [
        PostOut(
            id=ad.id, title=ad.title, category=ad.category, copy_text=ad.copy_text,
            image_url=f"/api/images/{ad.image_key}", handle=owner.handle, is_demo=owner.is_synthetic,
            posted_at=ad.feed_at, up=totals.get((ad.id, 1), 0), down=totals.get((ad.id, -1), 0),
            my_vote=mine.get(ad.id, 0), comments=comments.get(ad.id, 0), is_mine=owner.id == viewer.id,
        )
        for ad, owner in rows
    ]
