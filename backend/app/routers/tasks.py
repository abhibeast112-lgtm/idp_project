from datetime import timezone

from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import daily, feed, ledger, ranking, reliability, task_sets
from app.config import get_settings
from app.db import get_session
from app.errors import ApiError
from app.models import Ad, AdAnnotation, LedgerEntry, Task, TaskItem, User, now
from app.schemas import DailyOut, SubmitIn, SubmitOut, TaskAdOut, TaskOut
from app.security import current_user

router = APIRouter()


def task_ads(session: Session, task_id: int) -> list[tuple[int, Ad]]:
    query = (
        select(TaskItem.position, Ad)
        .join(Ad, Ad.id == TaskItem.ad_id)
        .where(TaskItem.task_id == task_id)
        .order_by(TaskItem.position)
    )
    return [tuple(row) for row in session.execute(query)]


def present(session: Session, task: Task) -> TaskOut:
    # Deliberately no title, owner or gold marker.
    items = [
        TaskAdOut(
            ad_id=ad.id,
            position=position,
            image_url=f"/api/images/{ad.image_key}",
            category=ad.category,
            copy_text=ad.copy_text,
            declared_audience=ad.declared_audience,
        )
        for position, ad in task_ads(session, task.id)
    ]
    settings = get_settings()
    size = len(items)
    return TaskOut(
        task_id=task.id, items=items, size=size,
        needs_reasons=size in settings.reason_round_sizes, reward=settings.round_rewards[size])


def open_task(session: Session, user: User) -> Task | None:
    query = select(Task).where(Task.reviewer_id == user.id, Task.submitted_at.is_(None))
    return session.scalar(query)


@router.get("/daily", response_model=DailyOut)
def daily_status(user: User = Depends(current_user), session: Session = Depends(get_session)):
    return daily.status(session, user)


@router.get("/tasks/next", response_model=TaskOut)
def next_task(user: User = Depends(current_user), session: Session = Depends(get_session)):
    size = daily.next_size(daily.status(session, user)["rounds_today"])
    task = open_task(session, user)
    if task:
        # Handing back the same set stops reviewers re-rolling until they like it.
        current = task_ads(session, task.id)
        if len(current) == size and all(ad.status == "live" for _, ad in current):
            return present(session, task)
        session.execute(delete(TaskItem).where(TaskItem.task_id == task.id))
        session.delete(task)
        session.flush()

    ads, has_gold = task_sets.choose(session, user, size)
    task = Task(reviewer_id=user.id, has_gold=has_gold, is_synthetic=user.is_synthetic)
    session.add(task)
    try:
        session.flush()
    except IntegrityError:  # another request created it first
        session.rollback()
        return present(session, open_task(session, user))
    session.add_all(TaskItem(task_id=task.id, ad_id=ad.id, position=i) for i, ad in enumerate(ads))
    session.commit()
    return present(session, task)


def invalid_reason(session: Session, task: Task, user: User, ads: list[Ad], duration_ms: int) -> str | None:
    if duration_ms < get_settings().round_min_seconds[len(ads)] * 1000:
        return "TOO_FAST"
    if any(ad.owner_id == user.id for ad in ads):
        return "OWN_AD"
    if frozenset(ad.id for ad in ads) in task_sets.seen_sets(session, user):
        return "DUPLICATE_SET"
    return None


def earned_today(session: Session, user: User) -> int:
    query = select(func.coalesce(func.sum(LedgerEntry.delta), 0)).where(
        LedgerEntry.user_id == user.id,
        LedgerEntry.reason == "task_reward",
        LedgerEntry.created_at >= daily.day_start(),
    )
    return session.scalar(query)


@router.post("/tasks/{task_id}/submit", response_model=SubmitOut)
def submit_task(
    task_id: int,
    body: SubmitIn,
    background: BackgroundTasks,
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
):
    settings = get_settings()
    task = session.get(Task, task_id)
    if task is None or task.reviewer_id != user.id:
        raise ApiError(404, "NOT_FOUND", "Task not found.")
    ads = [ad for _, ad in task_ads(session, task.id)]
    ids = {ad.id for ad in ads}

    # Fixable mistakes are rejected and leave the task open.
    if body.best_ad_id == body.worst_ad_id:
        raise ApiError(422, "VALIDATION_ERROR", "Best and worst must be different ads.")
    if not {body.best_ad_id, body.worst_ad_id} <= ids:
        raise ApiError(422, "VALIDATION_ERROR", "Pick ads from this set.")
    needs_reasons = len(ads) in settings.reason_round_sizes
    if needs_reasons and min(len(body.best_reason), len(body.worst_reason)) < settings.min_reason_length:
        raise ApiError(422, "VALIDATION_ERROR", f"Each reason needs at least {settings.min_reason_length} characters.")
    for tags in (body.best_tags, body.worst_tags):
        if tags and not set(tags.perceived_demographic) <= set(settings.demographics):
            raise ApiError(422, "VALIDATION_ERROR", "Unknown demographic option.")

    submitted = now()
    served = task.served_at
    if served.tzinfo is None:  # SQLite drops the time zone
        served = served.replace(tzinfo=timezone.utc)
    duration_ms = int((submitted - served).total_seconds() * 1000)
    reason = invalid_reason(session, task, user, ads, duration_ms)

    claimed = session.execute(
        update(Task)
        .where(Task.id == task.id, Task.submitted_at.is_(None))
        .values(
            submitted_at=submitted,
            duration_ms=duration_ms,
            best_ad_id=body.best_ad_id,
            worst_ad_id=body.worst_ad_id,
            best_reason=body.best_reason,
            worst_reason=body.worst_reason,
            is_valid=reason is None,
            invalid_reason=reason,
        )
    )
    if claimed.rowcount != 1:
        raise ApiError(409, "ALREADY_SUBMITTED", "This task was already submitted.")

    for polarity, ad_id, tags in (
        ("best", body.best_ad_id, body.best_tags),
        ("worst", body.worst_ad_id, body.worst_tags),
    ):
        session.add(
            AdAnnotation(task_id=task.id, ad_id=ad_id, reviewer_id=user.id, polarity=polarity, **(tags.model_dump() if tags else {}))
        )

    earned = 0
    session.flush()
    paused = reliability.is_paused(session, user)
    if reason is None:
        feed.promote(session, ads)
    if reason is None and not paused:
        room = settings.daily_token_cap - earned_today(session, user)
        earned = max(0, min(settings.round_rewards[len(ads)], room))
    if earned:
        ledger.apply(session, user, earned, "task_reward", "task", task.id)
    session.commit()
    session.refresh(user)
    if ranking.is_due(session):
        background.add_task(ranking.run_in_new_session, session.get_bind())
    return SubmitOut(
        valid=reason is None,
        invalid_reason=reason,
        rewards_paused=paused,
        tokens_earned=earned,
        token_balance=user.token_balance,
    )
