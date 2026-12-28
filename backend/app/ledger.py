"""The only code allowed to change token balances."""

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.errors import ApiError
from app.models import LedgerEntry, User


def apply(
    session: Session,
    user: User,
    delta: int,
    reason: str,
    ref_type: str,
    ref_id: int,
    *,
    allow_negative: bool = False,
) -> LedgerEntry:
    """Change a balance and record why. The caller commits."""
    # A single UPDATE, so two requests at once cannot both spend the same tokens.
    query = update(User).where(User.id == user.id)
    if delta < 0 and not allow_negative:
        query = query.where(User.token_balance + delta >= 0)
    balance = session.scalar(
        query.values(token_balance=User.token_balance + delta).returning(User.token_balance)
    )
    if balance is None:
        raise ApiError(402, "INSUFFICIENT_TOKENS", "You do not have enough tokens.")

    entry = LedgerEntry(
        user_id=user.id,
        delta=delta,
        reason=reason,
        ref_type=ref_type,
        ref_id=ref_id,
        balance_after=balance,
    )
    session.add(entry)
    session.flush()
    return entry


def find_mismatches(session: Session) -> list[tuple[int, int, int]]:
    """Consistency check: (user_id, cached balance, ledger sum) where they differ."""
    total = func.coalesce(func.sum(LedgerEntry.delta), 0)
    query = (
        select(User.id, User.token_balance, total)
        .outerjoin(LedgerEntry, LedgerEntry.user_id == User.id)
        .group_by(User.id, User.token_balance)
        .having(User.token_balance != total)
    )
    return [tuple(row) for row in session.execute(query)]
