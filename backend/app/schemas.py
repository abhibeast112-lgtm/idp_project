from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator


class RegisterIn(BaseModel):
    email: EmailStr
    handle: str = Field(min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def fits_bcrypt(cls, value: str) -> str:
        if len(value.encode()) > 72:
            raise ValueError("Password is too long")
        return value


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    handle: str
    role: str
    token_balance: int
    created_at: datetime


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
    created_at: datetime


class AdOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    category: str
    copy_text: str
    declared_audience: str
    status: str
    image_key: str
    created_at: datetime


class MetaOut(BaseModel):
    categories: list[str]
    demographics: list[str]
    signup_tokens: int
    post_ad_cost: int
    task_reward: int
    min_reason_length: int
    min_task_seconds: int
    max_image_bytes: int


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


class Tags(BaseModel):
    eyecatching: int | None = Field(None, ge=1, le=3)
    memorability: int | None = Field(None, ge=1, le=3)
    offensibility: int | None = Field(None, ge=-2, le=2)
    brand_inclusion: int | None = Field(None, ge=0, le=3)
    perceived_demographic: list[str] = Field(default_factory=list, max_length=20)


Reason = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class SubmitIn(BaseModel):
    best_ad_id: int
    worst_ad_id: int
    best_reason: Reason
    worst_reason: Reason
    best_tags: Tags = Field(default_factory=Tags)
    worst_tags: Tags = Field(default_factory=Tags)


class SubmitOut(BaseModel):
    valid: bool
    invalid_reason: str | None
    tokens_earned: int
    token_balance: int
