import secrets

from fastapi import APIRouter, Depends
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import ledger
from app.config import get_settings
from app.db import get_session
from app.errors import ApiError
from app.models import LedgerEntry, User
from app.schemas import AuthOut, LedgerOut, LoginIn, RegisterIn, UserOut
from app.security import create_token, current_user, hash_password, verify_password

router = APIRouter()


@router.post("/auth/register", response_model=AuthOut, status_code=201)
def register(body: RegisterIn, session: Session = Depends(get_session)):
    invite = get_settings().invite_code
    if invite and not secrets.compare_digest(body.invite_code.strip().encode(), invite.encode()):
        raise ApiError(403, "BAD_INVITE_CODE", "That invite code is not right.")
    email = body.email.lower()
    taken = ApiError(409, "ALREADY_REGISTERED", "That email or handle is already in use.")
    same = or_(User.email == email, func.lower(User.handle) == body.handle.lower())
    if session.scalar(select(User.id).where(same)):
        raise taken

    user = User(email=email, handle=body.handle, password_hash=hash_password(body.password))
    session.add(user)
    try:
        session.flush()
    except IntegrityError:
        raise taken from None
    ledger.apply(session, user, get_settings().signup_tokens, "signup", "user", user.id)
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
