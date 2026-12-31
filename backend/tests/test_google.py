import time

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from google.auth import crypt, jwt
from google.oauth2 import id_token

from app.config import Settings, get_settings
from app.models import User

CLIENT_ID = "test-client.apps.googleusercontent.com"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PRIVATE = KEY.private_bytes(
    serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
PUBLIC = KEY.public_key().public_bytes(
    serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)


@pytest.fixture(autouse=True)
def google(monkeypatch):
    """Google's public keys are replaced by a test key, so the real checks still run."""
    monkeypatch.setattr(get_settings(), "google_client_id", CLIENT_ID)
    monkeypatch.setattr(id_token, "_fetch_certs", lambda request, url: {"test": PUBLIC.decode()})


def token(**changes):
    now = int(time.time())
    claims = {"iss": "https://accounts.google.com", "aud": CLIENT_ID, "sub": "1001",
              "email": "new.person@gmail.com", "email_verified": True, "iat": now, "exp": now + 600}
    signer = crypt.RSASigner.from_string(PRIVATE, key_id="test")
    return jwt.encode(signer, claims | changes).decode()


def sign_in(client, **changes):
    return client.post("/api/auth/google", json={"credential": token(**changes)})


def test_new_google_user_gets_tokens_once(client):
    first = sign_in(client).json()
    again = sign_in(client).json()
    assert first["user"]["handle"] == "newperson"
    assert first["user"]["token_balance"] == again["user"]["token_balance"] == 10
    assert first["user"]["id"] == again["user"]["id"]


def test_google_only_account_has_no_password_login(client):
    sign_in(client)
    response = client.post("/api/auth/login", json={"email": "new.person@gmail.com", "password": "anything-at-all"})
    assert response.status_code == 401


@pytest.mark.parametrize("changes", [
    {"aud": "someone-else"}, {"iss": "https://evil.example"}, {"exp": int(time.time()) - 3600}])
def test_bad_tokens_are_rejected(client, changes):
    assert sign_in(client, **changes).status_code == 401


def test_unverified_email_is_rejected(client):
    assert sign_in(client, email_verified=False).status_code == 403


def test_gmail_opens_the_existing_account(client, session):
    session.add(User(email="new.person@gmail.com", handle="old_one", password_hash="x"))
    session.commit()
    assert sign_in(client).json()["user"]["handle"] == "old_one"


def test_other_domains_cannot_take_over_an_account(client, session):
    session.add(User(email="someone@example.com", handle="old_one", password_hash="x"))
    session.commit()
    assert sign_in(client, email="someone@example.com").status_code == 409


def test_taken_handle_gets_a_suffix(client, session):
    session.add(User(email="x@example.com", handle="NewPerson", password_hash="x"))
    session.commit()
    assert sign_in(client).json()["user"]["handle"].startswith("newperson_")


def test_off_without_a_client_id(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "google_client_id", None)
    assert sign_in(client).status_code == 403


def test_production_needs_a_way_to_sign_up():
    secret = "s" * 40
    with pytest.raises(ValueError):
        Settings(_env_file=None, environment="production", jwt_secret=secret)
    with pytest.raises(ValueError):  # demo login may not go online
        Settings(_env_file=None, environment="production", jwt_secret=secret, google_client_id=CLIENT_ID)
    settings = Settings(_env_file=None, environment="production", jwt_secret=secret, google_client_id=CLIENT_ID,
                        demo_login=False)
    assert not settings.email_signup
