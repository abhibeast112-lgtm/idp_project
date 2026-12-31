"""What an ad's owner sees. Nothing here identifies a reviewer."""

import math
from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import reliability, task_sets
from app.config import get_settings
from app.models import Ad, AdAnnotation, AdScore, RankingRun, Task, User
from app.ranking import to_score
from app.schemas import AdOut, ReportOut, ScoreOut, TagSummary

SCALES = ("eyecatching", "memorability", "offensibility", "brand_inclusion")


def latest_score(session: Session, ad: Ad) -> ScoreOut | None:
    run = session.scalar(select(RankingRun).order_by(RankingRun.id.desc()).limit(1))
    stored = run and session.get(AdScore, (ad.id, run.id))
    if not stored:
        return None
    strength = _logit(stored.score / 100)
    margin = 1.96 * stored.sigma
    return ScoreOut(
        score=round(stored.score),
        low=round(to_score(strength - margin)),
        high=round(to_score(strength + margin)),
        n_comparisons=stored.n_comparisons,
        updated_at=run.run_at,
    )


def _logit(p: float) -> float:
    p = min(max(p, 1e-9), 1 - 1e-9)
    return math.log(p / (1 - p))


def summarise(rows: list[tuple[AdAnnotation, Task]], polarity: str) -> TagSummary | None:
    chosen = [(note, task) for note, task in rows if note.polarity == polarity]
    if not chosen:
        return None
    averages = {}
    for scale in SCALES:
        values = [getattr(note, scale) for note, _ in chosen if getattr(note, scale) is not None]
        averages[scale] = round(sum(values) / len(values), 1) if values else None
    reasons = [task.best_reason if polarity == "best" else task.worst_reason for _, task in chosen]
    # Sorted, so the order says nothing about who wrote what or when.
    return TagSummary(count=len(chosen), reasons=sorted(r for r in reasons if r), **averages)


def build(session: Session, ad: Ad) -> ReportOut:
    needed = get_settings().report_min_reviewers
    query = (
        select(AdAnnotation, Task)
        .join(Task, Task.id == AdAnnotation.task_id)
        .where(AdAnnotation.ad_id == ad.id, Task.is_valid.is_(True))
    )
    paused: dict[int, bool] = {}
    rows = []
    for note, task in session.execute(query):
        if note.reviewer_id not in paused:
            paused[note.reviewer_id] = reliability.is_paused(session, session.get(User, note.reviewer_id))
        if not paused[note.reviewer_id] and (ad.is_synthetic or not task.is_synthetic):
            rows.append((note, task))

    # Only written lines count towards unlocking: tap-only rounds leave nothing to read.
    reviewers = len({
        note.reviewer_id for note, task in rows
        if (task.best_reason if note.polarity == "best" else task.worst_reason)
    })
    visible = rows if reviewers >= needed else []
    demographics = Counter(tag for note, _ in visible for tag in note.perceived_demographic)
    summary = AdOut.model_validate(ad)
    summary.n_reviews = task_sets.comparison_counts(session).get(ad.id, 0)
    return ReportOut(
        ad=summary,
        score=latest_score(session, ad),
        reviewers_with_comments=reviewers,
        reviewers_needed=needed,
        best=summarise(visible, "best"),
        worst=summarise(visible, "worst"),
        demographics=dict(demographics.most_common()) if visible else None,
    )
