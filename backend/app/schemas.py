from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, StringConstraints, computed_field, field_validator


# SQLite drops the time zone. Without it, browsers would read UTC times as local time.
UtcDatetime = Annotated[
    datetime, AfterValidator(lambda d: d if d.tzinfo else d.replace(tzinfo=timezone.utc))
]


class RegisterIn(BaseModel):
    email: EmailStr
    handle: str = Field(min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(min_length=8, max_length=72)
    code: str = Field(max_length=20)

    @field_validator("password")
    @classmethod
    def fits_bcrypt(cls, value: str) -> str:
        if len(value.encode()) > 72:
            raise ValueError("Password is too long")
        return value


class SendCodeIn(BaseModel):
    email: EmailStr
    handle: str = Field(min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_]+$")


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class GoogleIn(BaseModel):
    credential: str = Field(max_length=5000)


class DemoIn(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    handle: str
    role: str
    token_balance: int
    created_at: UtcDatetime


class AuthOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class LedgerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    delta: int
    reason: str
    balance_after: int
    created_at: UtcDatetime


class AdOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    category: str
    copy_text: str
    declared_audience: str
    status: str
    image_key: str = Field(exclude=True)
    created_at: UtcDatetime
    n_reviews: int = 0
    feed_at: UtcDatetime | None = None
    feed_comparisons: int = 0

    @computed_field
    @property
    def image_url(self) -> str:
        return f"/api/images/{self.image_key}"


class MetaOut(BaseModel):
    categories: list[str]
    demographics: list[str]
    signup_tokens: int
    post_ad_cost: int
    round_rewards: dict[int, int]
    min_reason_length: int
    max_image_bytes: int
    google_client_id: str | None
    email_signup: bool
    demo_login: bool
    feed_min_comparisons: int
    comment_max_length: int
    comment_cost: int


class TaskAdOut(BaseModel):
    ad_id: int
    position: int
    image_url: str
    category: str
    copy_text: str
    declared_audience: str


class TaskOut(BaseModel):
    task_id: int
    items: list[TaskAdOut]
    size: int
    needs_reasons: bool
    reward: int


class DailyOut(BaseModel):
    done: bool
    blocked: bool
    locked: bool
    rounds_today: int
    round_sizes: list[int]
    next_size: int
    streak: int


class Tags(BaseModel):
    eyecatching: int = Field(ge=1, le=3)
    memorability: int = Field(ge=1, le=3)
    offensibility: int = Field(ge=-2, le=2)
    brand_inclusion: int = Field(ge=0, le=3)
    perceived_demographic: list[str] = Field(min_length=1, max_length=20)


Reason = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class SubmitIn(BaseModel):
    best_ad_id: int
    worst_ad_id: int
    best_reason: Reason = ""
    worst_reason: Reason = ""
    best_tags: Tags | None = None
    worst_tags: Tags | None = None


class SubmitOut(BaseModel):
    valid: bool
    invalid_reason: str | None
    rewards_paused: bool
    tokens_earned: int
    token_balance: int


class ScoreOut(BaseModel):
    score: float
    low: float
    high: float
    n_comparisons: int
    updated_at: UtcDatetime


class TagSummary(BaseModel):
    count: int
    eyecatching: float | None
    memorability: float | None
    offensibility: float | None
    brand_inclusion: float | None
    reasons: list[str]


class CritiqueOut(BaseModel):
    source: Literal["gemini", "template"]
    ai_generated: bool
    model: str | None
    created_at: UtcDatetime | None
    strengths: list[str]
    weaknesses: list[str]
    suggestions: list[str]
    perceived_audience: str
    evidence_note: str


class PreviousOut(BaseModel):
    id: int
    title: str
    score: ScoreOut | None


class ReportOut(BaseModel):
    ad: AdOut
    score: ScoreOut | None
    reviewers_with_comments: int
    reviewers_needed: int
    best: TagSummary | None
    worst: TagSummary | None
    demographics: dict[str, int] | None
    previous: PreviousOut | None = None
    critique: CritiqueOut | None = None


class RunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    run_at: UtcDatetime
    n_tasks: int
    n_ads: int


class ReviewerOut(BaseModel):
    id: int
    handle: str
    gold_fails: int


class FlagIn(BaseModel):
    ad_id: int
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=500)]


class FlagOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    target_type: str
    target_id: int
    reporter_id: int
    reason: str
    status: str
    created_at: UtcDatetime


class DecisionIn(BaseModel):
    approve: bool


class PendingAdOut(AdOut):
    owner_id: int
    moderation_score: float | None


class AdminReviewOut(BaseModel):
    task_id: int
    reviewer: str
    polarity: str
    reason: str
    valid: bool
    invalid_reason: str | None


class MetricsOut(BaseModel):
    """Simulated users and reviews are left out of every number except synthetic_tasks."""

    users: int
    ads_by_status: dict[str, int]
    unchecked_live_ads: int
    valid_tasks: int
    invalid_tasks: dict[str, int]
    active_reviewers: int
    median_task_seconds: float | None
    synthetic_tasks: int
    open_flags: int
    ledger_mismatches: int


class PostOut(BaseModel):
    """An ad as the feed shows it."""

    id: int
    title: str
    category: str
    copy_text: str
    image_url: str
    handle: str
    is_demo: bool
    posted_at: UtcDatetime
    up: int
    down: int
    my_vote: int
    comments: int
    is_mine: bool


class FeedOut(BaseModel):
    posts: list[PostOut]
    next_offset: int | None


class VoteIn(BaseModel):
    value: Literal[-1, 0, 1]


class CommentIn(BaseModel):
    body: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]


class CommentOut(BaseModel):
    id: int
    handle: str
    is_demo: bool
    body: str
    created_at: UtcDatetime
    can_delete: bool


class ProfileOut(BaseModel):
    handle: str
    is_demo: bool
    joined: UtcDatetime
    streak: int
    upvotes: int
    comments_written: int
    posts: list[PostOut]
