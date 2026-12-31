from statistics import median

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import ledger, ranking, reliability
from app.config import get_settings
from app.db import get_session
from app.errors import ApiError
from app.models import Ad, AdAnnotation, Flag, LedgerEntry, Task, User, now
from app.schemas import (
    AdminReviewOut,
    DecisionIn,
    FlagOut,
    MetricsOut,
    PendingAdOut,
    ReviewerOut,
    RunOut,
)
from app.security import admin_user

router = APIRouter(prefix="/admin", dependencies=[Depends(admin_user)])


@router.post("/ranking/run", response_model=RunOut)
def run_ranking(session: Session = Depends(get_session)):
    record = ranking.run(session)
    if record is None:
        raise ApiError(409, "NO_DATA", "There are no usable reviews to rank yet.")
    return record


@router.get("/reviewers/paused", response_model=list[ReviewerOut])
def paused_reviewers(session: Session = Depends(get_session)):
    found = []
    for user in session.scalars(select(User)):
        if reliability.is_paused(session, user):
            found.append(ReviewerOut(id=user.id, handle=user.handle, gold_fails=reliability.gold_fails(session, user)))
    return found


@router.post("/reviewers/{user_id}/clear", status_code=204)
def clear_reviewer(user_id: int, session: Session = Depends(get_session)):
    user = session.get(User, user_id)
    if user is None:
        raise ApiError(404, "NOT_FOUND", "Reviewer not found.")
    user.gold_cleared_at = now()
    session.commit()


def ledger_entry(session: Session, reason: str, ref_type: str, ref_id: int) -> LedgerEntry | None:
    query = select(LedgerEntry).where(
        LedgerEntry.reason == reason, LedgerEntry.ref_type == ref_type, LedgerEntry.ref_id == ref_id)
    return session.scalar(query)


@router.get("/moderation", response_model=list[PendingAdOut])
def moderation_queue(session: Session = Depends(get_session)):
    return session.scalars(select(Ad).where(Ad.status == "pending").order_by(Ad.id)).all()


@router.post("/moderation/{ad_id}/decision", response_model=PendingAdOut)
def decide(ad_id: int, body: DecisionIn, session: Session = Depends(get_session)):
    """Approve a waiting ad, or reject a waiting or live one. Rejection refunds the posting cost."""
    ad = session.get(Ad, ad_id)
    if ad is None or ad.status == "removed":
        raise ApiError(404, "NOT_FOUND", "Ad not found.")
    if ad.status == "rejected" or (body.approve and ad.status != "pending"):
        raise ApiError(409, "ALREADY_DECIDED", "This ad does not need that decision.")
    ad.status = "live" if body.approve else "rejected"
    if not body.approve:
        charge = ledger_entry(session, "post_ad", "ad", ad.id)  # imported ads were never charged
        if charge:
            ledger.apply(session, session.get(User, ad.owner_id), -charge.delta, "rejected_refund", "ad", ad.id)
    session.commit()
    return ad


@router.get("/flags", response_model=list[FlagOut])
def open_flags(session: Session = Depends(get_session)):
    return session.scalars(select(Flag).where(Flag.status == "open").order_by(Flag.id)).all()


@router.post("/flags/{flag_id}/resolve", status_code=204)
def resolve_flag(flag_id: int, session: Session = Depends(get_session)):
    flag = session.get(Flag, flag_id)
    if flag is None:
        raise ApiError(404, "NOT_FOUND", "Flag not found.")
    flag.status = "resolved"
    session.commit()


@router.get("/ads/{ad_id}/reviews", response_model=list[AdminReviewOut])
def ad_reviews(ad_id: int, session: Session = Depends(get_session)):
    query = (
        select(AdAnnotation, Task, User.handle)
        .join(Task, Task.id == AdAnnotation.task_id)
        .join(User, User.id == AdAnnotation.reviewer_id)
        .where(AdAnnotation.ad_id == ad_id)
        .order_by(Task.id)
    )
    return [
        AdminReviewOut(
            task_id=task.id, reviewer=handle, polarity=note.polarity,
            reason=(task.best_reason if note.polarity == "best" else task.worst_reason) or "",
            valid=bool(task.is_valid), invalid_reason=task.invalid_reason)
        for note, task, handle in session.execute(query)
    ]


@router.post("/tasks/{task_id}/invalidate", status_code=204)
def invalidate_task(task_id: int, session: Session = Depends(get_session)):
    """Throw a review out and take back its token. Run the ranking again afterwards."""
    task = session.get(Task, task_id)
    if task is None or task.submitted_at is None:
        raise ApiError(404, "NOT_FOUND", "Review not found.")
    if not task.is_valid:
        raise ApiError(409, "ALREADY_INVALID", "This review does not count already.")
    task.is_valid, task.invalid_reason = False, "REMOVED_BY_ADMIN"
    if ledger_entry(session, "task_reward", "task", task.id):
        ledger.apply(
            session, session.get(User, task.reviewer_id), -get_settings().review_clawback,
            "review_clawback", "task", task.id, allow_negative=True)
    session.commit()


@router.get("/metrics", response_model=MetricsOut)
def metrics(session: Session = Depends(get_session)):
    real_task = (Task.submitted_at.is_not(None), Task.is_synthetic.is_(False))

    def count(model, *where):
        return session.scalar(select(func.count()).select_from(model).where(*where))

    def grouped(column, *where):
        return dict(session.execute(select(column, func.count()).where(*where).group_by(column)).all())

    durations = session.scalars(select(Task.duration_ms).where(*real_task, Task.is_valid.is_(True))).all()
    return MetricsOut(
        users=count(User, User.is_synthetic.is_(False)),
        ads_by_status=grouped(Ad.status, Ad.is_synthetic.is_(False)),
        unchecked_live_ads=count(
            Ad, Ad.status == "live", Ad.moderation_score.is_(None), Ad.is_synthetic.is_(False)),
        valid_tasks=len(durations),
        invalid_tasks=grouped(Task.invalid_reason, *real_task, Task.is_valid.is_(False)),
        active_reviewers=session.scalar(
            select(func.count(func.distinct(Task.reviewer_id))).where(*real_task, Task.is_valid.is_(True))),
        median_task_seconds=median(durations) / 1000 if durations else None,
        synthetic_tasks=count(Task, Task.submitted_at.is_not(None), Task.is_synthetic.is_(True)),
        open_flags=count(Flag, Flag.status == "open"),
        ledger_mismatches=len(ledger.find_mismatches(session)),
    )
