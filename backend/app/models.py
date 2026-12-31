"""Schema from spec section 6, plus image storage and synthetic/gold markers."""

from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
    event,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


def now() -> datetime:
    return datetime.now(timezone.utc)


def created_column() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), default=now)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('amateur','professional','admin')", name="role"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    handle: Mapped[str] = mapped_column(String(30), unique=True)
    password_hash: Mapped[str | None] = mapped_column(String(100))  # none for Google-only accounts
    google_sub: Mapped[str | None] = mapped_column(String(255), unique=True)  # Google's account id
    role: Mapped[str] = mapped_column(String(20), default="amateur")
    token_balance: Mapped[int] = mapped_column(default=0)
    is_synthetic: Mapped[bool] = mapped_column(default=False)
    # An admin's "these fails are forgiven" marker.
    gold_cleared_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_column()


class EmailCode(Base):
    """The latest sign-up code sent to an address."""

    __tablename__ = "email_codes"

    email: Mapped[str] = mapped_column(String(254), primary_key=True)
    code_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(default=0)
    sends: Mapped[int] = mapped_column(default=0)


class Ad(Base):
    __tablename__ = "ads"
    __table_args__ = (
        CheckConstraint("status IN ('pending','live','rejected','removed')", name="status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    parent_ad_id: Mapped[int | None] = mapped_column(ForeignKey("ads.id"))
    title: Mapped[str] = mapped_column(String(100))
    category: Mapped[str] = mapped_column(String(40), index=True)
    copy_text: Mapped[str] = mapped_column(Text, default="")
    declared_audience: Mapped[str] = mapped_column(String(200), default="")
    # Unguessable name used in the image URL, since <img> cannot send a login token.
    image_key: Mapped[str] = mapped_column(String(64), unique=True)
    status: Mapped[str] = mapped_column(String(10), default="pending", index=True)
    moderation_score: Mapped[float | None]
    # Deliberately broken ad used to check reviewers.
    is_gold_bad: Mapped[bool] = mapped_column(default=False)
    is_synthetic: Mapped[bool] = mapped_column(default=False)
    # When it reached the feed. Empty while it is still only in review sets.
    feed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    created_at: Mapped[datetime] = created_column()


class AdImage(Base):
    __tablename__ = "ad_images"

    ad_id: Mapped[int] = mapped_column(ForeignKey("ads.id", ondelete="CASCADE"), primary_key=True)
    content_type: Mapped[str] = mapped_column(String(40))
    data: Mapped[bytes] = mapped_column(LargeBinary, deferred=True)


class Task(Base):
    __tablename__ = "tasks"
    # At most one unfinished task per reviewer, even if two requests arrive at once.
    __table_args__ = (
        Index(
            "uq_tasks_one_open_per_reviewer",
            "reviewer_id",
            unique=True,
            sqlite_where=text("submitted_at IS NULL"),
            postgresql_where=text("submitted_at IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    served_at: Mapped[datetime] = created_column()
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_ms: Mapped[int | None]
    best_ad_id: Mapped[int | None] = mapped_column(ForeignKey("ads.id"))
    worst_ad_id: Mapped[int | None] = mapped_column(ForeignKey("ads.id"))
    best_reason: Mapped[str | None] = mapped_column(Text)
    worst_reason: Mapped[str | None] = mapped_column(Text)
    is_valid: Mapped[bool | None]
    invalid_reason: Mapped[str | None] = mapped_column(String(40))
    has_gold: Mapped[bool] = mapped_column(default=False)
    is_synthetic: Mapped[bool] = mapped_column(default=False)


class TaskItem(Base):
    __tablename__ = "task_items"
    __table_args__ = (UniqueConstraint("task_id", "position"),)

    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True)
    ad_id: Mapped[int] = mapped_column(ForeignKey("ads.id"), primary_key=True)
    position: Mapped[int]


class AdAnnotation(Base):
    __tablename__ = "ad_annotations"
    __table_args__ = (
        UniqueConstraint("task_id", "ad_id"),
        CheckConstraint("polarity IN ('best','worst')", name="polarity"),
        CheckConstraint("eyecatching BETWEEN 1 AND 3", name="eyecatching"),
        CheckConstraint("memorability BETWEEN 1 AND 3", name="memorability"),
        CheckConstraint("offensibility BETWEEN -2 AND 2", name="offensibility"),
        CheckConstraint("brand_inclusion BETWEEN 0 AND 3", name="brand_inclusion"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"))
    ad_id: Mapped[int] = mapped_column(ForeignKey("ads.id"), index=True)
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    polarity: Mapped[str] = mapped_column(String(5))
    eyecatching: Mapped[int | None]
    memorability: Mapped[int | None]
    offensibility: Mapped[int | None]
    brand_inclusion: Mapped[int | None]
    perceived_demographic: Mapped[list] = mapped_column(JSON, default=list)


class LedgerEntry(Base):
    __tablename__ = "token_ledger"
    # One entry per event, so a retried request cannot pay or charge twice.
    __table_args__ = (UniqueConstraint("user_id", "reason", "ref_type", "ref_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    delta: Mapped[int]
    reason: Mapped[str] = mapped_column(String(30))
    ref_type: Mapped[str] = mapped_column(String(20))
    ref_id: Mapped[int]
    balance_after: Mapped[int]
    created_at: Mapped[datetime] = created_column()


@event.listens_for(LedgerEntry, "before_update")
@event.listens_for(LedgerEntry, "before_delete")
def ledger_is_append_only(*_):
    raise RuntimeError("token_ledger is append-only")


class RankingRun(Base):
    __tablename__ = "ranking_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_at: Mapped[datetime] = created_column()
    method: Mapped[str] = mapped_column(String(40))
    n_tasks: Mapped[int]
    n_ads: Mapped[int]


class AdScore(Base):
    __tablename__ = "ad_scores"

    ad_id: Mapped[int] = mapped_column(ForeignKey("ads.id"), primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("ranking_runs.id"), primary_key=True)
    score: Mapped[float]
    sigma: Mapped[float]
    n_comparisons: Mapped[int]


class ReviewerStats(Base):
    __tablename__ = "reviewer_stats"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    n_tasks: Mapped[int] = mapped_column(default=0)
    gold_accuracy: Mapped[float | None]
    consensus_agreement: Mapped[float | None]
    weight: Mapped[float] = mapped_column(default=1.0)


class AiReport(Base):
    __tablename__ = "ai_reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    ad_id: Mapped[int] = mapped_column(ForeignKey("ads.id"), index=True)
    model_version: Mapped[str] = mapped_column(String(80))
    predicted_score: Mapped[float | None]
    percentile: Mapped[float | None]
    critique_json: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = created_column()


class Flag(Base):
    __tablename__ = "flags"

    id: Mapped[int] = mapped_column(primary_key=True)
    target_type: Mapped[str] = mapped_column(String(10))
    target_id: Mapped[int]
    reporter_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    reason: Mapped[str] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(10), default="open")
    created_at: Mapped[datetime] = created_column()


class Vote(Base):
    """A feed vote. Never used by the ranking."""

    __tablename__ = "votes"
    __table_args__ = (CheckConstraint("value IN (-1, 1)", name="value"),)

    ad_id: Mapped[int] = mapped_column(ForeignKey("ads.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    value: Mapped[int]


class Comment(Base):
    __tablename__ = "comments"
    # The ledger refers to comments by id, so a deleted comment's id must never be handed out again.
    __table_args__ = {"sqlite_autoincrement": True}

    id: Mapped[int] = mapped_column(primary_key=True)
    ad_id: Mapped[int] = mapped_column(ForeignKey("ads.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = created_column()
