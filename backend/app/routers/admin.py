from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import ranking, reliability
from app.db import get_session
from app.errors import ApiError
from app.models import User, now
from app.schemas import ReviewerOut, RunOut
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
