from datetime import timedelta

from app.models import Ad, Comment, User, now
from tests.test_ads_tasks import age_task, answer, balance, seed_ads, signup, upload


def review(client, session, headers):
    task = client.get("/api/tasks/next", headers=headers).json()
    age_task(session, task["task_id"])
    client.post(f"/api/tasks/{task['task_id']}/submit", headers=headers, json=answer(task["items"]))
    return [item["ad_id"] for item in task["items"]]


def feed(client, headers):
    return client.get("/api/feed", headers=headers).json()["posts"]


def test_ad_reaches_the_feed_after_enough_reviews(client, session, settings, monkeypatch):
    monkeypatch.setattr(settings, "feed_min_comparisons", 2)
    seed_ads(client)
    first, second = signup(client, "first"), signup(client, "second")
    shown = review(client, session, first)
    assert feed(client, first) == []
    both = set(shown) & set(review(client, session, second))
    assert {post["id"] for post in feed(client, first)} == both and both


def post(client, session, name="owner"):
    headers = signup(client, name)
    ad_id = upload(client, headers).json()["id"]
    ad = session.get(Ad, ad_id)
    ad.feed_at = ad.created_at
    session.commit()
    return headers, ad_id


def test_votes(client, session):
    owner, ad_id = post(client, session)
    fan = signup(client, "fan")
    url = f"/api/feed/{ad_id}/vote"
    assert client.put(url, headers=owner, json={"value": 1}).status_code == 403
    assert client.put(url, headers=fan, json={"value": 1}).json()["up"] == 1
    changed = client.put(url, headers=fan, json={"value": -1}).json()
    assert (changed["up"], changed["down"], changed["my_vote"]) == (0, 1, -1)
    assert client.put(url, headers=fan, json={"value": 0}).json()["down"] == 0
    assert client.put(url, headers=fan, json={"value": 5}).status_code == 422


def test_comments(client, session, settings, monkeypatch):
    monkeypatch.setattr(settings, "comments_per_minute", 2)
    owner, ad_id = post(client, session)
    fan = signup(client, "fan")
    url = f"/api/feed/{ad_id}/comments"
    assert client.post(url, headers=fan, json={"body": "x" * 301}).status_code == 422
    assert client.post(url, headers=fan, json={"body": "   "}).status_code == 422
    comment = client.post(url, headers=fan, json={"body": "nice"}).json()
    client.post(url, headers=fan, json={"body": "again"})
    assert client.post(url, headers=fan, json={"body": "third"}).status_code == 429
    assert [c["can_delete"] for c in client.get(url, headers=owner).json()] == [False, False]
    assert client.delete(f"/api/comments/{comment['id']}", headers=owner).status_code == 404
    assert client.delete(f"/api/comments/{comment['id']}", headers=fan).status_code == 204
    assert feed(client, fan)[0]["comments"] == 1


def test_profile_hides_email_and_unposted_ads(client, session):
    owner, _ = post(client, session)
    upload(client, owner)  # still in review
    fan = signup(client, "fan")
    profile = client.get("/api/users/OWNER", headers=fan).json()
    assert len(profile["posts"]) == 1 and "email" not in profile
    assert client.get("/api/users/nobody", headers=fan).status_code == 404


def test_feed_waits_for_the_daily(client, session, settings, monkeypatch):
    seed_ads(client)
    monkeypatch.setattr(settings, "daily_required", True)
    assert client.get("/api/feed", headers=signup(client, "late")).json()["code"] == "DAILY_REQUIRED"


def test_comment_costs_tokens_and_is_never_refunded(client, session):
    owner, ad_id = post(client, session)
    fan = signup(client, "fan")
    url = f"/api/feed/{ad_id}/comments"
    for _ in range(2):  # deleting must not free the id, or the second charge would clash
        comment_id = client.post(url, headers=fan, json={"body": "hello"}).json()["id"]
        assert client.delete(f"/api/comments/{comment_id}", headers=fan).status_code == 204
    assert balance(client, fan) == 6
    for _ in range(3):
        client.post(url, headers=fan, json={"body": "hello"})
        session.query(Comment).update({"created_at": now() - timedelta(hours=1)})
        session.commit()
    assert balance(client, fan) == 0
    assert client.post(url, headers=fan, json={"body": "hello"}).json()["code"] == "INSUFFICIENT_TOKENS"
    assert len(client.get(url, headers=fan).json()) == 3
