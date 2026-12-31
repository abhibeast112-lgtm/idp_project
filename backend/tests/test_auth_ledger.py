import pytest

from app import ledger, mailer
from app.config import get_settings
from app.errors import ApiError
from app.models import User

ACCOUNT = {"email": "Test@Example.com", "handle": "tester", "password": "long-enough-pw"}


def register(client, **changes):
    body = {**ACCOUNT, **changes}
    client.post("/api/auth/send-code", json={"email": body["email"], "handle": body["handle"]})
    code = mailer.send_code.__self__.get(body["email"].lower(), "000000")
    return client.post("/api/auth/register", json={"code": code, **body})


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


def send(client, email="new@example.com", handle="newbie"):
    return client.post("/api/auth/send-code", json={"email": email, "handle": handle})


def finish(client, code, email="new@example.com"):
    body = {"email": email, "handle": "newbie", "password": "long-enough-pw", "code": code}
    return client.post("/api/auth/register", json=body)


def test_account_needs_the_emailed_code(client, outbox):
    assert finish(client, "123456").json()["code"] == "BAD_CODE"  # none was sent
    assert send(client).status_code == 204
    code = outbox["new@example.com"]
    assert len(code) == 6 and code.isdigit()
    wrong = "000000" if code != "000000" else "111111"
    assert finish(client, wrong).json()["code"] == "BAD_CODE"
    assert finish(client, code).status_code == 201


def test_code_locks_after_too_many_guesses(client, outbox):
    send(client)
    code = outbox["new@example.com"]
    for _ in range(get_settings().code_max_attempts):
        finish(client, "wrong!")
    assert finish(client, code).json()["code"] == "BAD_CODE"


def test_code_expires(client, outbox, monkeypatch):
    monkeypatch.setattr(get_settings(), "code_expire_minutes", -1)
    send(client)
    assert finish(client, outbox["new@example.com"]).json()["code"] == "BAD_CODE"


def test_sending_is_limited(client, monkeypatch):
    assert send(client).status_code == 204
    assert send(client).json()["code"] == "TOO_SOON"
    monkeypatch.setattr(get_settings(), "code_resend_seconds", 0)
    for _ in range(get_settings().code_sends_per_hour - 1):
        assert send(client).status_code == 204
    assert send(client).json()["code"] == "TOO_MANY_CODES"
    monkeypatch.setattr(get_settings(), "email_daily_cap", 5)
    assert send(client, "other@example.com", "other").json()["code"] == "EMAIL_LIMIT"


def test_no_email_for_taken_accounts(client, outbox):
    register(client)
    outbox.clear()
    assert send(client, ACCOUNT["email"], "fresh").json()["code"] == "ALREADY_REGISTERED"
    assert not outbox
