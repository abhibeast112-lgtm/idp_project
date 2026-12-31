from datetime import timedelta

import pytest

from app import daily
from app.models import Task, now
from tests.test_ads_tasks import age_task, balance, seed_ads, signup, upload


@pytest.fixture
def real_daily(settings, monkeypatch):
    for name, value in {"round_sizes": [2, 3, 5], "round_rewards": {2: 1, 3: 2, 5: 3},
                        "round_min_seconds": {2: 8, 3: 4, 5: 6}, "reason_round_sizes": [2],
                        "daily_required": True, "gold_rate": 0.0}.items():
        monkeypatch.setattr(settings, name, value)


def play(client, session, headers, **extra):
    task = client.get("/api/tasks/next", headers=headers).json()
    age_task(session, task["task_id"])
    body = {"best_ad_id": task["items"][0]["ad_id"], "worst_ad_id": task["items"][1]["ad_id"], **extra}
    return task, client.post(f"/api/tasks/{task['task_id']}/submit", headers=headers, json=body)


LINES = {"best_reason": "the headline is clear", "worst_reason": "too much going on"}


def status(client, headers):
    return client.get("/api/daily", headers=headers).json()


def test_daily_runs_2_3_5_then_unlocks(client, session, settings, monkeypatch, request):
    seed_ads(client, owners=4, each=3)  # 12 ads: exactly enough for 2 + 3 + 5
    request.getfixturevalue("real_daily")
    reviewer = signup(client, "reviewer")
    assert status(client, reviewer)["locked"]
    assert upload(client, reviewer).json()["code"] == "DAILY_REQUIRED"

    task, response = play(client, session, reviewer)
    assert task["size"] == 2 and task["needs_reasons"] and response.status_code == 422
    sizes, earned = [], []
    for extra in (LINES, {}, {}):
        task, response = play(client, session, reviewer, **extra)
        sizes.append(task["size"])
        earned.append(response.json()["tokens_earned"])
    assert sizes == [2, 3, 5] and earned == [1, 2, 3]
    now_status = status(client, reviewer)
    assert now_status["done"] and not now_status["locked"] and now_status["streak"] == 1
    assert balance(client, reviewer) == 16
    assert upload(client, reviewer).status_code == 201


def test_earning_stops_at_the_daily_cap(client, session, settings, monkeypatch, request):
    seed_ads(client, owners=5, each=3)
    request.getfixturevalue("real_daily")
    monkeypatch.setattr(settings, "recent_tasks_excluded", 0)
    monkeypatch.setattr(settings, "daily_token_cap", 4)
    reviewer = signup(client, "reviewer")
    earned = [play(client, session, reviewer, **LINES)[1].json()["tokens_earned"] for _ in range(4)]
    assert earned == [1, 2, 1, 0]


def test_nobody_is_locked_out_without_ads(client, request):
    request.getfixturevalue("real_daily")
    result = status(client, signup(client, "early"))
    assert result["blocked"] and not result["locked"]


def test_streak_counts_days_in_a_row(client, session, settings, monkeypatch, request):
    seed_ads(client, owners=4, each=3)
    request.getfixturevalue("real_daily")
    monkeypatch.setattr(settings, "recent_tasks_excluded", 0)
    reviewer = signup(client, "reviewer")
    for _ in range(3):
        play(client, session, reviewer, **LINES)
    for task in session.query(Task).filter(Task.submitted_at.is_not(None)):
        task.submitted_at = now() - timedelta(days=1)
    session.commit()
    result = status(client, reviewer)
    assert result["streak"] == 1 and result["rounds_today"] == 0 and result["locked"]
    assert daily.local_day(now() - timedelta(days=1)) < daily.local_day(now())
