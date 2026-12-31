from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.errors import ApiError
from app.models import Ad, Flag, Task, TaskItem, User
from app.schemas import FlagIn, FlagOut
from app.security import current_user

router = APIRouter()


@router.post("/flags", response_model=FlagOut, status_code=201)
def flag_ad(body: FlagIn, user: User = Depends(current_user), session: Session = Depends(get_session)):
    """Report an ad you were shown, or a problem with the feedback on your own ad."""
    ad = session.get(Ad, body.ad_id)
    shown = select(Task.id).join(TaskItem, TaskItem.task_id == Task.id).where(
        Task.reviewer_id == user.id, TaskItem.ad_id == body.ad_id)
    if ad is None or ad.status == "removed" or (ad.owner_id != user.id and session.scalar(shown.limit(1)) is None):
        raise ApiError(404, "NOT_FOUND", "Ad not found.")
    query = select(Flag).where(
        Flag.reporter_id == user.id, Flag.target_type == "ad", Flag.target_id == ad.id, Flag.status == "open")
    existing = session.scalar(query)
    if existing:
        return existing
    flag = Flag(target_type="ad", target_id=ad.id, reporter_id=user.id, reason=body.reason)
    session.add(flag)
    session.commit()
    return flag
