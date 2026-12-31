import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import mailer
from app.config import get_settings
from app.db import Base, get_session, make_engine
from app.main import app


@pytest.fixture(autouse=True)
def outbox(monkeypatch):
    """Sign-up codes by email address, instead of sending anything."""
    sent = {}
    monkeypatch.setattr(mailer, "send_code", sent.__setitem__)
    return sent


@pytest.fixture(autouse=True)
def settings(monkeypatch):
    """Keeps a developer's .env, and any real API key in it, out of the tests."""
    current = get_settings()
    for name, value in {"gemini_api_key": None, "critique_model": None, "google_client_id": None,
                        "email_backend": "console", "environment": "development", "demo_login": True,
                        # Most tests use one plain 5-ad round; test_daily.py covers the real daily.
                        "round_sizes": [5], "round_rewards": {5: 1}, "round_min_seconds": {5: 8},
                        "reason_round_sizes": [5], "daily_required": False}.items():
        monkeypatch.setattr(current, name, value)
    return current


@pytest.fixture
def factory():
    engine = make_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    yield sessionmaker(engine, expire_on_commit=False)
    engine.dispose()


@pytest.fixture
def session(factory):
    with factory() as session:
        yield session


@pytest.fixture
def client(factory):
    def override():
        with factory() as session:
            yield session

    app.dependency_overrides[get_session] = override
    yield TestClient(app)
    app.dependency_overrides.clear()
