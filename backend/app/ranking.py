"""Bradley-Terry ranking from best/worst picks (spec section 8A).

The pairs from one 5-ad set are not independent, so the reported uncertainty is
narrower than the truth. Plackett-Luce would handle this better (stretch goal).
"""

from collections import defaultdict
from datetime import timezone

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import reliability
from app.config import get_settings
from app.models import Ad, AdScore, RankingRun, ReviewerStats, Task, TaskItem, User

METHOD = "weighted-bradley-terry-v1"


def fit(pairs: list[tuple[int, int, float]], n: int, precision: float) -> tuple[np.ndarray, np.ndarray]:
    """pairs are (winner, loser, weight) over items 0..n-1. Returns (strength, sigma)."""
    winners, losers, weights = (np.array(column) for column in zip(*pairs))
    winners, losers = winners.astype(int), losers.astype(int)

    def loss(theta):
        margin = theta[winners] - theta[losers]
        value = weights @ np.logaddexp(0, -margin) + precision / 2 * theta @ theta
        slope = -weights * expit(-margin)
        gradient = precision * theta
        np.add.at(gradient, winners, slope)
        np.add.at(gradient, losers, -slope)
        return value, gradient

    theta = minimize(loss, np.zeros(n), jac=True, method="L-BFGS-B").x
    # Laplace approximation: uncertainty from the curvature at the best fit.
    p = expit(theta[winners] - theta[losers])
    curvature = weights * p * (1 - p)
    hessian = np.eye(n) * precision
    np.add.at(hessian, (winners, winners), curvature)
    np.add.at(hessian, (losers, losers), curvature)
    np.add.at(hessian, (winners, losers), -curvature)
    np.add.at(hessian, (losers, winners), -curvature)
    sigma = np.sqrt(np.diag(np.linalg.inv(hessian)))
    return theta, sigma


def to_score(strength: float) -> float:
    """0-100: the estimated chance of being preferred over an average ad."""
    return float(100 * expit(strength))


def collect(session: Session):
    """Usable picks, as {reviewer_id: [(winner_ad, loser_ad)]} plus check results."""
    ads = {ad.id: ad for ad in session.scalars(select(Ad))}
    items = defaultdict(list)
    for task_id, ad_id in session.execute(select(TaskItem.task_id, TaskItem.ad_id)):
        items[task_id].append(ad_id)

    paused = {u.id for u in session.scalars(select(User)) if reliability.is_paused(session, u)}
    pairs, gold, used = defaultdict(list), defaultdict(lambda: [0, 0]), defaultdict(int)
    for task in session.scalars(select(Task).where(Task.is_valid.is_(True)).order_by(Task.id)):
        failed = False
        if task.has_gold:
            failed = ads[task.best_ad_id].is_gold_bad
            gold[task.reviewer_id][0] += not failed
            gold[task.reviewer_id][1] += 1
        if failed or task.reviewer_id in paused:
            continue
        middle = [a for a in items[task.id] if a not in (task.best_ad_id, task.worst_ad_id)]
        found = [(task.best_ad_id, other) for other in [*middle, task.worst_ad_id]]
        found += [(other, task.worst_ad_id) for other in middle]
        usable = [
            (w, l)
            for w, l in found
            if not (ads[w].is_gold_bad or ads[l].is_gold_bad)
            # Simulated reviews never count towards a real ad.
            and not (task.is_synthetic and not (ads[w].is_synthetic and ads[l].is_synthetic))
        ]
        if usable:
            pairs[task.reviewer_id] += usable
            used[task.reviewer_id] += 1
    return pairs, gold, used


def run(session: Session) -> RankingRun | None:
    precision = get_settings().rank_prior_precision
    pairs, gold, used = collect(session)
    ad_ids = sorted({ad for found in pairs.values() for pair in found for ad in pair})
    if not ad_ids:
        return None
    index = {ad_id: i for i, ad_id in enumerate(ad_ids)}
    indexed = {r: [(index[w], index[l]) for w, l in found] for r, found in pairs.items()}

    weights = {}
    for reviewer, own in indexed.items():
        # Compare each reviewer with a ranking built without them.
        others = [(w, l, 1.0) for r, found in indexed.items() if r != reviewer for w, l in found]
        agreed = total = 0
        if others:
            strength, _ = fit(others, len(ad_ids), precision)
            known = {i for w, l, _ in others for i in (w, l)}
            judged = [(w, l) for w, l in own if w in known and l in known]
            total = len(judged)
            agreed = sum(bool(strength[w] > strength[l]) for w, l in judged)
        passed, seen = gold.get(reviewer, (0, 0))
        weights[reviewer] = reliability.weight(agreed, total, passed, seen)

        stats = session.get(ReviewerStats, reviewer) or ReviewerStats(user_id=reviewer)
        stats.n_tasks = used[reviewer]
        stats.gold_accuracy = passed / seen if seen else None
        stats.consensus_agreement = agreed / total if total else None
        stats.weight = weights[reviewer]
        session.add(stats)

    weighted = [(w, l, weights[r]) for r, found in indexed.items() for w, l in found]
    strength, sigma = fit(weighted, len(ad_ids), precision)
    counts = defaultdict(int)
    for w, l, _ in weighted:
        counts[w] += 1
        counts[l] += 1

    record = RankingRun(method=METHOD, n_tasks=sum(used.values()), n_ads=len(ad_ids))
    session.add(record)
    session.flush()
    session.add_all(
        AdScore(
            ad_id=ad_id,
            run_id=record.id,
            score=to_score(strength[i]),
            sigma=float(sigma[i]),  # on the strength scale, not the 0-100 score
            n_comparisons=counts[i],
        )
        for ad_id, i in index.items()
    )
    session.commit()
    return record


def is_due(session: Session) -> bool:
    last = session.scalar(select(func.max(RankingRun.run_at)))
    query = select(func.count()).select_from(Task).where(Task.is_valid.is_(True))
    if last is not None:
        query = query.where(Task.submitted_at > last.replace(tzinfo=last.tzinfo or timezone.utc))
    return session.scalar(query) >= get_settings().rank_every


def run_in_new_session(bind) -> None:
    with Session(bind) as session:
        run(session)
