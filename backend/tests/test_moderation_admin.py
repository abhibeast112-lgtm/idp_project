import pytest

from app import gemini
from app.models import Ad, Task, User
from tests.test_ads_tasks import age_task, answer, balance, png, seed_ads, signup, upload


def admin_headers(client, session):
    headers = signup(client, "boss")
    session.query(User).filter_by(handle="boss").one().role = "admin"
    session.commit()
    return headers


def fake_gemini(monkeypatch, settings, reply):
    calls = []

    def generate(system, prompt, image, content_type):
        calls.append(prompt)
        if reply is None:
            raise gemini.GeminiError
        return reply

    monkeypatch.setattr(settings, "gemini_api_key", "test-key")
    monkeypatch.setattr(gemini, "generate_json", generate)
    return calls


def test_demo_login_takes_any_name_and_reuses_the_account(client, settings, monkeypatch):
    first = client.post("/api/auth/demo", json={"name": "Priya"}).json()
    again = client.post("/api/auth/demo", json={"name": "priya"}).json()
    assert first["user"]["id"] == again["user"]["id"] and first["user"]["token_balance"] == 10
    monkeypatch.setattr(settings, "demo_login", False)
    assert client.post("/api/auth/demo", json={"name": "priya"}).status_code == 403


@pytest.mark.parametrize("reply, status", [({"score": 0.1}, "live"), ({"score": 0.9}, "pending"),
                                           ({"nonsense": 1}, "pending"), (None, "pending")])
def test_upload_check(client, monkeypatch, settings, reply, status):
    owner = signup(client, "owner")
    fake_gemini(monkeypatch, settings, reply)
    assert upload(client, owner).json()["status"] == status


def test_rejection_refunds_once(client, session, monkeypatch, settings):
    admin, owner = admin_headers(client, session), signup(client, "owner")
    fake_gemini(monkeypatch, settings, {"score": 1})
    ad_id = upload(client, owner).json()["id"]
    assert [ad["id"] for ad in client.get("/api/admin/moderation", headers=admin).json()] == [ad_id]
    url = f"/api/admin/moderation/{ad_id}/decision"
    assert client.post(url, headers=owner, json={"approve": True}).status_code == 403
    assert client.post(url, headers=admin, json={"approve": False}).json()["status"] == "rejected"
    assert client.post(url, headers=admin, json={"approve": False}).status_code == 409
    assert balance(client, owner) == 10


def test_revision_links_to_the_original(client):
    owner, other = signup(client, "owner"), signup(client, "other")
    first = upload(client, owner).json()["id"]
    form = {"files": {"image": ("ad.png", png(), "image/png")}, "data": {"title": "v2", "category": "Tech"}}
    assert client.post(f"/api/ads/{first}/revise", headers=other, **form).status_code == 404
    second = client.post(f"/api/ads/{first}/revise", headers=owner, **form).json()["id"]
    report = client.get(f"/api/ads/{second}/report", headers=owner).json()
    assert report["previous"]["id"] == first
    assert balance(client, owner) == 4


def test_critique_is_labelled_and_falls_back(client, monkeypatch, settings):
    owner = signup(client, "owner")
    ad_id = upload(client, owner).json()["id"]
    url = f"/api/ads/{ad_id}/critique"
    assert client.post(url, headers=owner).json()["source"] == "template"
    fake_gemini(monkeypatch, settings, None)
    assert client.post(url, headers=owner).json()["ai_generated"] is False
    calls = fake_gemini(monkeypatch, settings, {
        "strengths": ["clear"], "weaknesses": [], "suggestions": [], "perceived_audience": "students",
        "evidence_note": "thin"})
    assert client.post(url, headers=owner).json()["source"] == "gemini"
    assert client.post(url, headers=owner).json()["strengths"] == ["clear"]
    assert len(calls) == 1  # the second click is inside the cooldown
    assert client.get(f"/api/ads/{ad_id}/report", headers=owner).json()["critique"]["ai_generated"] is True


def test_flag_and_throw_out_a_review(client, session):
    admin = admin_headers(client, session)
    seed_ads(client)
    reviewer, outsider = signup(client, "reviewer"), signup(client, "outsider")
    task = client.get("/api/tasks/next", headers=reviewer).json()
    age_task(session, task["task_id"])
    client.post(f"/api/tasks/{task['task_id']}/submit", headers=reviewer, json=answer(task["items"]))
    ad_id = task["items"][0]["ad_id"]
    flag = {"ad_id": ad_id, "reason": "looks copied"}
    assert client.post("/api/flags", headers=outsider, json=flag).status_code == 404
    flag_id = client.post("/api/flags", headers=reviewer, json=flag).json()["id"]
    assert client.post("/api/flags", headers=reviewer, json=flag).json()["id"] == flag_id

    reviews = client.get(f"/api/admin/ads/{ad_id}/reviews", headers=admin).json()
    assert reviews[0]["reviewer"] == "reviewer"
    assert balance(client, reviewer) == 11
    url = f"/api/admin/tasks/{task['task_id']}/invalidate"
    assert client.post(url, headers=admin).status_code == 204
    assert client.post(url, headers=admin).status_code == 409
    assert balance(client, reviewer) == 10
    metrics = client.get("/api/admin/metrics", headers=admin).json()
    assert metrics["invalid_tasks"] == {"REMOVED_BY_ADMIN": 1}
    assert metrics["open_flags"] == 1 and metrics["ledger_mismatches"] == 0
    assert client.post(f"/api/admin/flags/{flag_id}/resolve", headers=admin).status_code == 204
    assert client.get("/api/admin/flags", headers=admin).json() == []
