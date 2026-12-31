import io
import random
from datetime import timedelta

import pytest
from PIL import Image

from app import ledger, mailer, task_sets
from app.config import get_settings
from app.errors import ApiError
from app.models import Ad, Task, User, now


def png() -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (40, 30), "red").save(out, "PNG")
    return out.getvalue()


def signup(client, name):
    body = {"email": f"{name}@example.com", "handle": name, "password": "long-enough-pw"}
    client.post("/api/auth/send-code", json={"email": body["email"], "handle": name})
    body["code"] = mailer.send_code.__self__[body["email"]]
    token = client.post("/api/auth/register", json=body).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def upload(client, headers, data=None, category="Tech"):
    return client.post(
        "/api/ads",
        headers=headers,
        files={"image": ("ad.png", data or png(), "image/png")},
        data={"title": "Secret title", "category": category},
    )


def balance(client, headers):
    return client.get("/api/me", headers=headers).json()["token_balance"]


def seed_ads(client, owners=2, each=3):
    for n in range(owners):
        headers = signup(client, f"owner{n}")
        for _ in range(each):
            assert upload(client, headers).status_code == 201


def age_task(session, task_id, seconds=60):
    session.get(Task, task_id, populate_existing=True).served_at = now() - timedelta(seconds=seconds)
    session.commit()


TAGS = {"eyecatching": 3, "memorability": 2, "offensibility": 0, "brand_inclusion": 1,
        "perceived_demographic": ["18-24"]}


def answer(items, **changes):
    return {
        "best_ad_id": items[0]["ad_id"],
        "worst_ad_id": items[1]["ad_id"],
        "best_reason": "clear headline and offer",
        "worst_reason": "text is unreadable here",
        "best_tags": TAGS,
        "worst_tags": TAGS,
        **changes,
    }


def test_upload_costs_tokens_until_none_left(client):
    headers = signup(client, "owner")
    ads = [upload(client, headers) for _ in range(3)]
    assert balance(client, headers) == 1
    assert upload(client, headers).json()["code"] == "INSUFFICIENT_TOKENS"
    assert len(client.get("/api/me/ads", headers=headers).json()) == 3

    assert client.get("/api/me/ads", headers=headers).json()[0]["created_at"].endswith("Z")
    served = client.get(ads[0].json()["image_url"])
    assert served.headers["content-type"] == "image/webp"


def test_bad_file_costs_nothing(client):
    headers = signup(client, "owner")
    assert upload(client, headers, b"<svg onload=alert(1)>").json()["code"] == "INVALID_IMAGE"
    assert balance(client, headers) == 10


def test_delete_hides_ad_and_others_cannot_see_it(client):
    headers, other = signup(client, "owner"), signup(client, "other")
    ad = upload(client, headers).json()
    assert client.get(f"/api/ads/{ad['id']}", headers=other).status_code == 404
    assert client.delete(f"/api/ads/{ad['id']}", headers=other).status_code == 404
    assert client.delete(f"/api/ads/{ad['id']}", headers=headers).status_code == 204
    assert client.get(ad["image_url"]).status_code == 404


def test_review_flow_pays_once_and_hides_identity(client, session):
    seed_ads(client)
    headers = signup(client, "reviewer")
    task = client.get("/api/tasks/next", headers=headers).json()
    assert len(task["items"]) == 5
    assert "Secret title" not in str(task) and "owner" not in str(task)
    assert client.get("/api/tasks/next", headers=headers).json()["task_id"] == task["task_id"]

    age_task(session, task["task_id"])
    url = f"/api/tasks/{task['task_id']}/submit"
    result = client.post(url, headers=headers, json=answer(task["items"])).json()
    assert result == {"valid": True, "invalid_reason": None, "rewards_paused": False,
                      "tokens_earned": 1, "token_balance": 11}
    again = client.post(url, headers=headers, json=answer(task["items"]))
    assert again.json()["code"] == "ALREADY_SUBMITTED"
    assert balance(client, headers) == 11
    assert ledger.find_mismatches(session) == []


def test_too_fast_earns_nothing(client):
    seed_ads(client)
    headers = signup(client, "reviewer")
    task = client.get("/api/tasks/next", headers=headers).json()
    result = client.post(f"/api/tasks/{task['task_id']}/submit", headers=headers, json=answer(task["items"]))
    assert result.json()["invalid_reason"] == "TOO_FAST"
    assert balance(client, headers) == 10


def test_fixable_mistakes_leave_task_open(client, session):
    seed_ads(client)
    headers = signup(client, "reviewer")
    task = client.get("/api/tasks/next", headers=headers).json()
    url = f"/api/tasks/{task['task_id']}/submit"
    age_task(session, task["task_id"])
    first = task["items"][0]["ad_id"]
    for bad in ({"worst_ad_id": first}, {"best_ad_id": 9999}, {"best_reason": "   short   "},
                {"worst_tags": {**TAGS, "perceived_demographic": []}}, {"best_tags": {"eyecatching": 1}}):
        assert client.post(url, headers=headers, json=answer(task["items"], **bad)).status_code == 422
    assert client.post(url, headers=headers, json=answer(task["items"])).json()["valid"]


def test_daily_cap(client, session, monkeypatch):
    monkeypatch.setattr(get_settings(), "daily_token_cap", 0)
    seed_ads(client)
    headers = signup(client, "reviewer")
    task = client.get("/api/tasks/next", headers=headers).json()
    age_task(session, task["task_id"])
    result = client.post(f"/api/tasks/{task['task_id']}/submit", headers=headers, json=answer(task["items"])).json()
    assert result["valid"] and result["tokens_earned"] == 0


def test_own_ads_never_served(client):
    seed_ads(client, owners=1, each=3)
    other = signup(client, "second")
    for _ in range(3):
        upload(client, other)
    response = client.get("/api/tasks/next", headers=other)
    assert response.status_code == 409 and response.json()["code"] == "NOT_ENOUGH_ADS"


def make_pool(session, categories, gold=0):
    reviewer = User(email="r@example.com", handle="r", password_hash="x")
    owner = User(email="o@example.com", handle="o", password_hash="x")
    session.add_all([reviewer, owner])
    session.flush()
    for i, category in enumerate(categories + ["Other"] * gold):
        session.add(Ad(owner_id=owner.id, title="t", category=category, image_key=str(i),
                       status="live", is_gold_bad=i >= len(categories)))
    session.commit()
    return reviewer


def test_same_category_when_enough_else_mixed(session):
    reviewer = make_pool(session, ["Tech"] * 6 + ["SaaS"] * 2)
    served = set()
    for seed in range(40):
        ads, _ = task_sets.choose(session, reviewer, 5, random.Random(seed))
        categories = {ad.category for ad in ads}
        assert categories == {"Tech"} or "SaaS" in categories
        served |= categories
    assert served == {"Tech", "SaaS"}  # the small category is not starved


def test_gold_ad_only_when_selected(session, monkeypatch):
    reviewer = make_pool(session, ["Tech"] * 5, gold=1)
    monkeypatch.setattr(get_settings(), "gold_rate", 1.0)
    ads, has_gold = task_sets.choose(session, reviewer, 5)
    assert has_gold and len(ads) == 5 and sum(ad.is_gold_bad for ad in ads) == 1
    monkeypatch.setattr(get_settings(), "gold_rate", 0.0)
    ads, has_gold = task_sets.choose(session, reviewer, 5)
    assert not has_gold and not any(ad.is_gold_bad for ad in ads)


def test_too_few_ads(session):
    reviewer = make_pool(session, ["Tech"] * 4)
    with pytest.raises(ApiError):
        task_sets.choose(session, reviewer, 5)
