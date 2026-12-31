import re
import secrets

from fastapi import APIRouter, Depends
from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import google_auth, ledger, signup_codes
from app.config import get_settings
from app.db import get_session
from app.errors import ApiError
from app.models import EmailCode, LedgerEntry, User
from app.schemas import AuthOut, DemoIn, GoogleIn, LedgerOut, LoginIn, RegisterIn, SendCodeIn, UserOut
from app.security import create_token, current_user, hash_password, verify_password

router = APIRouter()


def ensure_free(session: Session, email: str, handle: str) -> None:
    same = or_(User.email == email, func.lower(User.handle) == handle.lower())
    if session.scalar(select(User.id).where(same)):
        raise ApiError(409, "ALREADY_REGISTERED", "That email or handle is already in use.")


def require_email_signup() -> None:
    if not get_settings().email_signup:
        raise ApiError(403, "EMAIL_SIGNUP_OFF", "Use Continue with Google to create an account.")


def create_account(session: Session, **fields) -> User:
    """Adds a user with the sign-up tokens. The caller commits."""
    user = User(**fields)
    session.add(user)
    try:
        session.flush()
    except IntegrityError:
        raise ApiError(409, "ALREADY_REGISTERED", "That email or handle is already in use.") from None
    ledger.apply(session, user, get_settings().signup_tokens, "signup", "user", user.id)
    return user


def free_handle(session: Session, email: str) -> str:
    base = re.sub(r"[^A-Za-z0-9_]", "", email.split("@")[0])[:20]
    if len(base) < 3:
        base = "reviewer"
    handle = base
    while session.scalar(select(User.id).where(func.lower(User.handle) == handle.lower())):
        handle = f"{base}_{secrets.randbelow(10000):04d}"
    return handle


@router.post("/auth/demo", response_model=AuthOut)
def demo(body: DemoIn, session: Session = Depends(get_session)):
    """No password: whatever is typed picks an account, creating it the first time."""
    if not get_settings().demo_login:
        raise ApiError(403, "DEMO_OFF", "Demo login is turned off.")
    name = body.name.lower()
    email = name if "@" in name else f"{re.sub(r'[^a-z0-9_.-]', '', name) or 'demo'}@demo.local"
    user = session.scalar(select(User).where(User.email == email))
    if user is None and "@" not in name:
        user = session.scalar(select(User).where(func.lower(User.handle) == name))
    if user is None:
        user = create_account(session, email=email[:254], handle=free_handle(session, email))
        session.commit()
        session.refresh(user)
    return AuthOut(access_token=create_token(user), user=user)


@router.post("/auth/google", response_model=AuthOut)
def google(body: GoogleIn, session: Session = Depends(get_session)):
    claims = google_auth.verify(body.credential)
    email = claims["email"].lower()
    user = session.scalar(select(User).where(User.google_sub == claims["sub"]))
    if user is None:
        user = session.scalar(select(User).where(User.email == email))
        if user is None:
            user = create_account(session, email=email, handle=free_handle(session, email), google_sub=claims["sub"])
        elif user.google_sub is None and google_auth.owns_email(claims):
            user.google_sub = claims["sub"]
        else:
            raise ApiError(409, "ALREADY_REGISTERED", "That email has an account. Log in with your password.")
        session.commit()
        session.refresh(user)
    return AuthOut(access_token=create_token(user), user=user)


@router.post("/auth/send-code", status_code=204)
def send_code(body: SendCodeIn, session: Session = Depends(get_session)):
    require_email_signup()
    email = body.email.lower()
    ensure_free(session, email, body.handle)
    signup_codes.send(session, email)


@router.post("/auth/register", response_model=AuthOut, status_code=201)
def register(body: RegisterIn, session: Session = Depends(get_session)):
    require_email_signup()
    email = body.email.lower()
    ensure_free(session, email, body.handle)
    signup_codes.check(session, email, body.code)

    user = create_account(session, email=email, handle=body.handle, password_hash=hash_password(body.password))
    session.execute(delete(EmailCode).where(EmailCode.email == email))
    session.commit()
    session.refresh(user)
    return AuthOut(access_token=create_token(user), user=user)


@router.post("/auth/login", response_model=AuthOut)
def login(body: LoginIn, session: Session = Depends(get_session)):
    user = session.scalar(select(User).where(User.email == body.email.lower()))
    if user is None or not verify_password(body.password, user.password_hash):
        raise ApiError(401, "BAD_CREDENTIALS", "Wrong email or password.")
    return AuthOut(access_token=create_token(user), user=user)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user


@router.get("/me/ledger", response_model=list[LedgerOut])
def my_ledger(user: User = Depends(current_user), session: Session = Depends(get_session)):
    query = select(LedgerEntry).where(LedgerEntry.user_id == user.id).order_by(LedgerEntry.id.desc())
    return session.scalars(query).all()
