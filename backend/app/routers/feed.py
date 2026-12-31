from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import daily, feed, ledger
from app.config import get_settings
from app.db import get_session
from app.errors import ApiError
from app.models import Ad, Comment, User, Vote, now
from app.schemas import CommentIn, CommentOut, FeedOut, PostOut, ProfileOut, VoteIn

router = APIRouter()


def post_or_404(session: Session, ad_id: int):
    row = session.execute(feed.visible().where(Ad.id == ad_id)).first()
    if row is None:
        raise ApiError(404, "NOT_FOUND", "Post not found.")
    return row


@router.get("/feed", response_model=FeedOut)
def read_feed(
    offset: int = Query(0, ge=0),
    user: User = Depends(daily.require_daily),
    session: Session = Depends(get_session),
):
    size = get_settings().feed_page_size
    query = feed.visible().order_by(Ad.feed_at.desc(), Ad.id.desc()).offset(offset).limit(size + 1)
    rows = session.execute(query).all()
    more = offset + size if len(rows) > size else None
    return FeedOut(posts=feed.posts(session, rows[:size], user), next_offset=more)


@router.put("/feed/{ad_id}/vote", response_model=PostOut)
def vote(ad_id: int, body: VoteIn, user: User = Depends(daily.require_daily), session: Session = Depends(get_session)):
    row = post_or_404(session, ad_id)
    if row[0].owner_id == user.id:
        raise ApiError(403, "OWN_POST", "You cannot vote on your own post.")
    current = session.get(Vote, (ad_id, user.id))
    if body.value == 0:
        if current:
            session.delete(current)
    elif current:
        current.value = body.value
    else:
        session.add(Vote(ad_id=ad_id, user_id=user.id, value=body.value))
    session.commit()
    return feed.posts(session, [row], user)[0]


def present(comment: Comment, author: User, viewer: User) -> CommentOut:
    return CommentOut(
        id=comment.id, handle=author.handle, is_demo=author.is_synthetic, body=comment.body,
        created_at=comment.created_at, can_delete=author.id == viewer.id or viewer.role == "admin")


@router.get("/feed/{ad_id}/comments", response_model=list[CommentOut])
def read_comments(ad_id: int, user: User = Depends(daily.require_daily), session: Session = Depends(get_session)):
    post_or_404(session, ad_id)
    query = select(Comment, User).join(User, User.id == Comment.user_id).where(Comment.ad_id == ad_id)
    return [present(comment, author, user) for comment, author in session.execute(query.order_by(Comment.id))]


@router.post("/feed/{ad_id}/comments", response_model=CommentOut, status_code=201)
def add_comment(
    ad_id: int, body: CommentIn, user: User = Depends(daily.require_daily), session: Session = Depends(get_session)
):
    settings = get_settings()
    post_or_404(session, ad_id)
    if len(body.body) > settings.comment_max_length:
        raise ApiError(422, "VALIDATION_ERROR", f"Comments can be at most {settings.comment_max_length} characters.")
    recent = select(func.count()).select_from(Comment).where(
        Comment.user_id == user.id, Comment.created_at >= now() - timedelta(minutes=1))
    if session.scalar(recent) >= settings.comments_per_minute:
        raise ApiError(429, "TOO_MANY_COMMENTS", "Slow down a little before commenting again.")
    comment = Comment(ad_id=ad_id, user_id=user.id, body=body.body)
    session.add(comment)
    session.flush()
    ledger.apply(session, user, -settings.comment_cost, "comment", "comment", comment.id)
    session.commit()
    return present(comment, user, user)


@router.delete("/comments/{comment_id}", status_code=204)
def delete_comment(
    comment_id: int, user: User = Depends(daily.require_daily), session: Session = Depends(get_session)
):
    comment = session.get(Comment, comment_id)
    if comment is None or (comment.user_id != user.id and user.role != "admin"):
        raise ApiError(404, "NOT_FOUND", "Comment not found.")
    session.delete(comment)
    session.commit()


@router.get("/users/{handle}", response_model=ProfileOut)
def profile(handle: str, user: User = Depends(daily.require_daily), session: Session = Depends(get_session)):
    person = session.scalar(select(User).where(func.lower(User.handle) == handle.lower()))
    if person is None:
        raise ApiError(404, "NOT_FOUND", "No one here by that name.")
    rows = session.execute(feed.visible().where(Ad.owner_id == person.id).order_by(Ad.feed_at.desc())).all()
    posts = feed.posts(session, rows, user)
    written = select(func.count()).select_from(Comment).where(Comment.user_id == person.id)
    return ProfileOut(
        handle=person.handle, is_demo=person.is_synthetic, joined=person.created_at,
        streak=daily.streak(daily.rounds_by_day(session, person), len(get_settings().round_sizes)),
        upvotes=sum(post.up for post in posts), comments_written=session.scalar(written), posts=posts)
