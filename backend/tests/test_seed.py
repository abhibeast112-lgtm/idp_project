import random

from sqlalchemy import select

from app import ledger
from app.models import Ad, Task, User
from scripts.seed import seed


def test_seed_is_repeatable_and_flagged(session):
    assert seed(session, random.Random(1))
    assert not seed(session, random.Random(1))
    for model in (User, Ad, Task):
        assert all(row.is_synthetic for row in session.scalars(select(model)))
    assert ledger.find_mismatches(session) == []
