import pytest

from app import ledger
from app.config import get_settings
from app.errors import ApiError
from app.models import User

ACCOUNT = {"email": "Test@Example.com", "handle": "tester", "password": "long-enough-pw"}


def register(client, **changes):
    return client.post("/api/auth/register", json={**ACCOUNT, **changes})


def make_user(session):
    user = User(email="a@example.com", handle="a", password_hash="x")
    session.add(user)
    session.flush()
    ledger.apply(session, user, 10, "signup", "user", user.id)
    session.commit()
    return user


def test_register_gives_signup_tokens_and_login_works(client):
    created = register(client)
    assert created.status_code == 201
    assert created.json()["user"]["token_balance"] == 10

    login = client.post("/api/auth/login", json={"email": "test@example.com", "password": ACCOUNT["password"]})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert client.get("/api/me", headers=headers).json()["handle"] == "tester"
    entries = client.get("/api/me/ledger", headers=headers).json()
    assert [(e["delta"], e["balance_after"]) for e in entries] == [(10, 10)]


def test_duplicates_rejected_regardless_of_case(client):
    register(client)
    assert register(client, handle="other", email="TEST@example.com").json()["code"] == "ALREADY_REGISTERED"
    assert register(client, handle="TESTER", email="new@example.com").status_code == 409


def test_wrong_password_and_missing_token(client):
    register(client)
    wrong = client.post("/api/auth/login", json={"email": ACCOUNT["email"], "password": "wrong-password"})
    assert wrong.status_code == 401
    assert client.get("/api/me").json()["code"] == "UNAUTHORIZED"
    assert client.get("/api/me", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_validation_error_does_not_echo_password(client):
    response = register(client, password="short")
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert "short" not in response.text.replace("at least", "")


def test_cannot_overspend(session):
    user = make_user(session)
    with pytest.raises(ApiError):
        ledger.apply(session, user, -11, "post_ad", "ad", 1)
    session.rollback()
    assert session.get(User, user.id, populate_existing=True).token_balance == 10
    assert ledger.find_mismatches(session) == []


def test_same_event_cannot_be_paid_twice(session):
    user = make_user(session)
    ledger.apply(session, user, 1, "task_reward", "task", 7)
    session.commit()
    with pytest.raises(Exception, match="(?i)unique"):
        ledger.apply(session, user, 1, "task_reward", "task", 7)
    session.rollback()
    assert session.get(User, user.id, populate_existing=True).token_balance == 11


def test_ledger_is_append_only(session):
    user = make_user(session)
    entry = ledger.apply(session, user, 1, "task_reward", "task", 1)
    session.commit()
    entry.delta = 100
    with pytest.raises(RuntimeError):
        session.commit()


def test_consistency_check_finds_drift(session):
    user = make_user(session)
    session.get(User, user.id).token_balance = 99
    session.commit()
    assert ledger.find_mismatches(session) == [(user.id, 99, 10)]


def test_invite_code(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "invite_code", "join-advit")
    assert register(client).json()["code"] == "BAD_INVITE_CODE"
    assert register(client, invite_code="join-advit").status_code == 201
