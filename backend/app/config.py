"""All settings. Every value can be overridden by an environment variable or .env."""

from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_SECRET = "dev-only-secret-change-me-before-deploying"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    database_url: str = "sqlite:///./advit.db"
    jwt_secret: str = DEV_SECRET
    invite_code: str | None = None  # if set, needed to sign up
    jwt_expire_minutes: int = 60 * 24 * 7
    cors_origins: list[str] = ["http://localhost:5173"]

    # Token economy (spec section 4)
    signup_tokens: int = 10
    post_ad_cost: int = 3
    task_reward: int = 1
    review_clawback: int = 1
    daily_reward_cap: int = 10

    # Task validity and set construction (spec sections 4 and 5)
    min_task_seconds: int = 8
    min_reason_length: int = 10
    task_size: int = 5
    recent_tasks_excluded: int = 3

    gold_rate: float = 0.2  # share of tasks that include a broken check ad

    categories: list[str] = [
        "E-Commerce", "Food & Drink", "Fashion", "Tech", "SaaS", "Fitness", "Education", "Other",
    ]
    demographics: list[str] = [
        "13-17", "18-24", "25-34", "35-49", "50+",
        "students", "professionals", "parents", "gamers", "fitness", "tech", "fashion", "food",
    ]
    max_image_bytes: int = 5 * 1024 * 1024
    max_image_side: int = 1600

    @property
    def invite_required(self) -> bool:
        return bool(self.invite_code)

    gemini_api_key: str | None = None
    critique_model: str | None = None

    @model_validator(mode="after")
    def check_secret(self):
        if self.environment == "production" and self.jwt_secret == DEV_SECRET:
            raise ValueError("JWT_SECRET must be set in production")
        if self.environment == "production" and not self.invite_code:
            raise ValueError("INVITE_CODE must be set in production")
        return self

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
