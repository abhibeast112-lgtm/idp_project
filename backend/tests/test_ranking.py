import random

from sqlalchemy import select

from app import ranking, reliability
from app.config import get_settings
from app.models import Ad, AdScore, User
from tests.test_ads_tasks import age_task, answer, png, seed_ads, signup


def test_fit_recovers_known_order():
    rng = random.Random(3)
    truth = [-2.0, -1.0, 0.0, 1.0, 2.0]
    pairs = []
    for _ in range(600):
        a, b = rng.sample(range(5), 2)
        wins = rng.random() < 1 / (1 + pow(2.718, truth[b] - truth[a]))
        pairs.append((a, b, 1.0) if wins else (b, a, 1.0))
    strength, sigma = ranking.fit(pairs, 5, 1.0)
    assert list(strength.argsort()) == [0, 1, 2, 3, 4]
    assert all(sigma > 0)


def test_more_data_means_less_uncertainty():
    few = ranking.fit([(0, 1, 1.0)] * 3, 2, 1.0)[1]
    many = ranking.fit([(0, 1, 1.0)] * 30, 2, 1.0)[1]
    assert many[0] < few[0]


def test_weights_penalise_chance_level_and_failed_checks():
    new = reliability.weight(0, 0, 0, 0)
    assert new == 1.0
    assert reliability.weight(90, 100, 0, 0) > new > reliability.weight(50, 100, 0, 0)
    assert reliability.weight(70, 100, 0, 3) < reliability.weight(70, 100, 3, 3)


def review(client, session, headers, pick_best=None):
    task = client.get("/api/tasks/next", headers=headers).json()
    items = task["items"]
    changes = {}
    if pick_best:
        best = next(i["ad_id"] for i in items if i["ad_id"] in pick_best)
        changes = {"best_ad_id": best, "worst_ad_id": next(i["ad_id"] for i in items if i["ad_id"] != best)}
    age_task(session, task["task_id"])
    return client.post(f"/api/tasks/{task['task_id']}/submit", headers=headers, json=answer(items, **changes)).json()


def test_two_failed_checks_pause_rewards_until_cleared(client, session, monkeypatch):
    monkeypatch.setattr(get_settings(), "gold_rate", 1.0)
    monkeypatch.setattr(get_settings(), "recent_tasks_excluded", 0)
    seed_ads(client, owners=3, each=3)
    gold = session.get(Ad, 1)
    gold.is_gold_bad = True
    session.commit()
    headers = signup(client, "clicker")

    first = review(client, session, headers, pick_best={1})
    second = review(client, session, headers, pick_best={1})
    assert (first["tokens_earned"], first["rewards_paused"]) == (1, False)
    assert (second["tokens_earned"], second["rewards_paused"]) == (0, True)
    assert ranking.run(session) is None  # nothing from this reviewer is used

    boss = signup(client, "boss")
    assert client.get("/api/admin/reviewers/paused", headers=boss).status_code == 403
    session.scalar(select(User).where(User.handle == "boss")).role = "admin"
    session.commit()
    paused = client.get("/api/admin/reviewers/paused", headers=boss).json()
    assert [(p["handle"], p["gold_fails"]) for p in paused] == [("clicker", 2)]
    assert client.post(f"/api/admin/reviewers/{paused[0]['id']}/clear", headers=boss).status_code == 204
    assert review(client, session, headers)["rewards_paused"] is False


def test_report_unlocks_after_three_reviewers_and_hides_identity(client, session, monkeypatch):
    monkeypatch.setattr(get_settings(), "rank_every", 1)
    seed_ads(client, owners=1, each=3)
    other = signup(client, "second")
    for _ in range(2):
        assert client.post("/api/ads", headers=other, files={"image": ("a.png", png(), "image/png")},
                           data={"title": "x", "category": "Tech"}).status_code == 201

    target = session.get(Ad, 1)
    owner = client.post("/api/auth/login", json={"email": "owner0@example.com", "password": "long-enough-pw"})
    owner = {"Authorization": f"Bearer {owner.json()['access_token']}"}
    for n in range(3):
        report = client.get(f"/api/ads/{target.id}/report", headers=owner).json()
        assert report["best"] is None and report["demographics"] is None
        assert review(client, session, signup(client, f"rev{n}"), pick_best={target.id})["valid"]

    report = client.get(f"/api/ads/{target.id}/report", headers=owner).json()
    assert report["best"]["count"] == 3 and report["demographics"] == {"18-24": 3}
    score = report["score"]
    assert score["low"] <= score["score"] <= score["high"] and score["score"] > 50
    assert "rev0" not in str(report)
    assert session.scalar(select(AdScore.ad_id)) is not None  # ranked automatically
    assert client.get(f"/api/ads/{target.id}/report", headers=other).status_code == 404
