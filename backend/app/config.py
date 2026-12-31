"""All settings. Every value can be overridden by an environment variable or .env."""

from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_SECRET = "dev-only-secret-change-me-before-deploying"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    database_url: str = "sqlite:///./advit.db"
    jwt_secret: str = DEV_SECRET

    # Lets anyone in with any email or name, no password. Local use only.
    demo_login: bool = True

    # "Continue with Google". The client ID is public, not a secret.
    google_client_id: str | None = None

    # Sign-up codes. "console" prints them in the server terminal; "brevo" emails them.
    email_backend: Literal["console", "brevo"] = "console"
    brevo_api_key: str | None = None
    email_from: str | None = None  # a sender address verified in Brevo
    code_expire_minutes: int = 10
    code_max_attempts: int = 5
    code_resend_seconds: int = 60
    code_sends_per_hour: int = 5
    email_daily_cap: int = 200
    jwt_expire_minutes: int = 60 * 24 * 7
    cors_origins: list[str] = ["http://localhost:5173"]

    # Token economy (spec section 4)
    signup_tokens: int = 10
    post_ad_cost: int = 3
    daily_token_cap: int = 10  # most tokens a user can earn by reviewing in one day

    # The daily: one round of each size, in this order. Extra rounds repeat the cycle.
    round_sizes: list[int] = [2, 3, 5]
    round_rewards: dict[int, int] = {2: 1, 3: 1, 5: 1}
    round_min_seconds: dict[int, int] = {2: 8, 3: 4, 5: 6}
    reason_round_sizes: list[int] = [2]  # rounds that need a written line per pick
    daily_required: bool = True  # the rest of the app stays closed until the daily is done
    daily_timezone: str = "Asia/Kolkata"

    # Feed
    feed_min_comparisons: int = 10  # real review rounds before a new ad reaches the feed
    feed_page_size: int = 10
    comment_max_length: int = 300
    comment_cost: int = 2  # never refunded, even if the comment is deleted
    comments_per_minute: int = 5

    # Task validity and set construction (spec sections 4 and 5)
    min_reason_length: int = 10
    recent_tasks_excluded: int = 3

    gold_rate: float = 0.2  # share of tasks that include a broken check ad
    gold_fail_limit: int = 2  # picks of a broken ad as best before rewards pause

    # Ranking and reviewer weighting (spec section 8, A and B)
    rank_every: int = 10  # recompute after this many new reviews
    rank_prior_precision: float = 1.0  # strength of the pull towards "average"
    weight_prior_agreement: float = 0.7  # assumed agreement for a new reviewer
    weight_prior_pairs: int = 20
    weight_min: float = 0.2
    weight_max: float = 1.5

    report_min_reviewers: int = 3  # before written feedback is shown

    categories: list[str] = [
        "E-Commerce", "Food & Drink", "Fashion", "Tech", "SaaS", "Fitness", "Education", "Other",
    ]
    demographics: list[str] = [
        "13-17", "18-24", "25-34", "35-49", "50+",
        "students", "professionals", "parents", "gamers", "fitness", "tech", "fashion", "food",
    ]
    max_image_bytes: int = 5 * 1024 * 1024
    max_image_side: int = 1600

    gemini_api_key: str | None = None
    critique_model: str | None = None  # blank means gemini_default_model
    gemini_default_model: str = "gemini-3.8-flash"
    gemini_timeout_seconds: int = 30
    critique_cooldown_seconds: int = 60
    critique_daily_cap: int = 100
    moderation_threshold: float = 0.5  # at or above this, an admin decides

    @model_validator(mode="after")
    def check_secret(self):
        if self.environment == "production" and self.jwt_secret == DEV_SECRET:
            raise ValueError("JWT_SECRET must be set in production")
        if self.environment == "production" and self.demo_login:
            raise ValueError("DEMO_LOGIN must be false in production: it lets anyone use any account")
        if self.environment == "production" and not (self.google_client_id or self.email_signup):
            raise ValueError("Set GOOGLE_CLIENT_ID, or nobody can sign up")
        if self.email_backend == "brevo" and not (self.brevo_api_key and self.email_from):
            raise ValueError("Set BREVO_API_KEY and EMAIL_FROM to send email")
        return self

    @property
    def email_signup(self) -> bool:
        # A code printed in a production log can never reach the person signing up.
        return self.email_backend != "console" or self.environment != "production"

    @property
    def sqlalchemy_url(self) -> str:
        # Hosts hand out postgres:// URLs; SQLAlchemy needs the driver named.
        for prefix in ("postgres://", "postgresql://"):
            if self.database_url.startswith(prefix):
                return "postgresql+psycopg://" + self.database_url[len(prefix):]
        return self.database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
