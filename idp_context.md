# IDP Context: Crowdsourced Ad Evaluation Platform

Read this whole file before touching code. It is the single source of truth for what we are building, what is already decided, and what is still open.

## 0. Instructions for Claude Code

1. **Audit before building.** Some work already exists in this repo (frontend and possibly parts of a backend). Do not assume its state. First inspect the repo, then write `STATUS.md` listing: what exists, what runs, the frontend framework and version, any existing API calls the frontend makes, any existing DB schema, and what is broken or missing. Show me `STATUS.md` before large changes.
2. **The existing frontend is the source of truth for UI.** Adapt the backend contract to it where cheap. If the frontend must change, list the changes in `STATUS.md` rather than rewriting it.
3. **Do not overwrite existing files blindly.** Prefer additive changes. Commit in small steps.
4. **Anything marked ASSUMPTION is a default I chose, not a team decision.** Make it a config value, not a hardcoded constant, so it can be changed.
5. **Anything marked STRETCH is out of scope until the MVP works end to end.**
6. **Deadline: 4 January 2027.** Today is 28 December 2026. Cut scope before cutting quality of the core loop (Section 12).
7. Ask me the questions in Section 14 early, in one batch, then proceed with the defaults for anything unanswered.

## 1. The project in one paragraph

A cooperative peer-review platform where aspiring marketers (students, freelancers, junior marketers, small founders) upload advertisements and review each other's. Reviewing is the currency: users spend tokens to post an ad and earn tokens by reviewing. Reviews are collected as **forced comparisons**: the reviewer sees five ads and must pick the best and the worst. The comparisons are turned into a quality ranking, and once enough data exists, a model trained on that data scores a newly uploaded ad instantly and an LLM writes a grounded critique. The ML is the point of the project: ranking from noisy human comparisons, reviewer reliability estimation, and a learned ad-quality predictor.

- **Course:** BACSE291 Innovative Design Project, VIT Vellore, SCOPE. Guide: Ms. Rohini S.
- **Team:** 5 second-year B.Tech CSE students. Domain: HCI and UX, application area digital advertising and creative optimization.
- **Formal title:** "AI + user analysis on advertisement trends/techniques for growing marketers".

## 2. Problem, objectives, gaps (as presented to faculty)

**Problem:** Ad creative has a high failure rate and unpredictable ROI. Small teams cannot afford live A/B testing, and design forums (Reddit, Behance) give aesthetic praise rather than marketing critique.

**Objectives (official wording, condensed):**
- **O1:** A fair point economy. Balance the cost to post against the reward for reviewing. Encourage reviews without over-punishing posting.
- **O2:** Structured, non-free-text review metrics that reflect ad quality and reduce subjectivity, plus competent moderation against trolls and targeted discouragement.
- **O3:** Once enough crowd data exists, train a predictive model that gives automatic, immediate feedback when a user uploads an ad.
- Community goal: a spectrum of marketing experience giving and receiving constructive feedback.

**Research gaps we claim:** G1 no low-cost pre-flight creative validation. G2 unstructured design forums. G3 no feature-level diagnostics (which element drove the score). G4 gamified platforms are vulnerable to farming, collusion and Sybil attacks. G5 rubric scoring causes rater fatigue and inconsistency versus pairwise comparison.

**Success metrics in the deck:** review turnaround time, peer-to-AI score alignment, user ad performance improvement. See Section 13 for how to measure these honestly. "Real-world ad performance" is not measurable in one semester, so we measure agreement with held-out human rankings and score change across ad revisions instead.

## 3. Users and core flows

Roles: `amateur` (default), `professional` (verified marketer, higher review weight, ASSUMPTION: set manually by admin), `admin` (moderation).

1. **Sign up** and receive 10 tokens.
2. **Upload ad** (image, optional copy text, product category, declared target audience). Costs 3 tokens. Ad enters a moderation check, then goes live.
3. **Instant AI report** on upload (once the model exists): predicted quality score and percentile, structured critique. Before the model exists, show an LLM-only critique clearly labelled as such.
4. **Review task:** serve one set of 5 ads. Reviewer picks best and worst, writes a short reason for each, and tags only those two ads on the rubric (Section 5). Submitting earns 1 token.
5. **Ad page:** owner sees ranking score with uncertainty, aggregated tags, anonymized reasons, demographic distribution, AI report.
6. **Revise:** owner uploads a revised version linked to the original (`parent_ad_id`). Used to measure improvement.
7. **Admin:** moderation queue, flagged reviews, platform metrics.

## 4. Token economy (ASSUMPTION values, all in config)

| Event | Delta |
|---|---|
| Signup | +10 |
| Post ad | -3 (reject if balance < 3) |
| Valid completed comparison task | +1 |
| Ad rejected by moderation | +3 refund |
| Review later invalidated (flagged, failed quality checks) | -1 clawback |

Rules:
- Ledger is **append-only** (`token_ledger`). `users.token_balance` is a cached sum, with a nightly consistency check.
- Daily earn cap per user (default 10 task rewards per day).
- A task counts as valid only if: duration at least `MIN_TASK_SECONDS` (default 8), best differs from worst, reasons meet minimum length (default 10 chars), not the reviewer's own ads, no duplicate of the same ad set.
- Economics sanity: a user earns 1 token per review, so posting 3 ads costs about 9 reviews of effort beyond the starter 10. Faculty may ask why 3, 1, 10. Cite Xiao, Dorfler, van der Schaar (2014) for the framing (moral hazard and adverse selection) and show a small simulation if time allows. STRETCH.

## 5. Review mechanic and annotation schema

**Mechanic:** best-worst scaling over sets of 5 (grounded in Kiritchenko and Mohammad, 2017). Only the chosen best and chosen worst ads receive rubric tags, to keep reviewer load low (this resolves gap G5: the comparison carries quality, the rubric is secondary).

**Rubric tags (per tagged ad, all optional except as noted):**
- `eyecatching`: 1 to 3
- `memorability`: 1 to 3
- `offensibility`: -2 to 2
- `brand_inclusion`: 0 to 3
- `perceived_demographic`: multi-select from a fixed list (age band, gender-neutral interest groups), stored as an array

**Set construction rules (task generator):**
- Exactly 5 live ads, never the reviewer's own, never ads the reviewer already saw in the last N tasks.
- Prefer ads with the fewest comparisons or highest ranking uncertainty (a light bandit or uncertainty-sampling policy). Mix 1 "gold" ad pair when available (Section 8).
- Prefer the same product category when at least 5 exist, otherwise fall back to mixed.
- Randomize display order. Store the order served (position bias analysis).
- If fewer than 5 live ads exist, return `409 NOT_ENOUGH_ADS` with a clear message (cold start, Section 9).

## 6. Data model (starting point, adapt to what exists)

- `users`: id, email, handle, password_hash, role, token_balance, created_at
- `ads`: id, owner_id, parent_ad_id (nullable), title, category, copy_text, declared_audience, image_path, status (`pending`, `live`, `rejected`, `removed`), moderation_score, created_at
- `tasks`: id, reviewer_id, served_at, submitted_at, duration_ms, best_ad_id, worst_ad_id, best_reason, worst_reason, is_valid, invalid_reason, has_gold
- `task_items`: task_id, ad_id, position
- `ad_annotations`: id, task_id, ad_id, reviewer_id, polarity (`best` or `worst`), eyecatching, memorability, offensibility, brand_inclusion, perceived_demographic (array)
- `token_ledger`: id, user_id, delta, reason, ref_type, ref_id, balance_after, created_at
- `ranking_runs`: id, run_at, method, n_tasks, n_ads
- `ad_scores`: ad_id, run_id, score (0 to 100), sigma, n_comparisons
- `reviewer_stats`: user_id, n_tasks, gold_accuracy, consensus_agreement, weight
- `ai_reports`: id, ad_id, model_version, predicted_score, percentile, critique_json, created_at
- `flags`: id, target_type, target_id, reporter_id, reason, status

## 7. API surface (REST, JSON, OpenAPI auto-docs)

```
POST /auth/register          POST /auth/login          GET /me
GET  /me/ledger
POST /ads (multipart)        GET /ads/{id}             GET /me/ads
POST /ads/{id}/revise
GET  /tasks/next             POST /tasks/{id}/submit
GET  /ads/{id}/report        (scores, tags, reasons, demographics, AI report)
POST /flags
GET  /admin/moderation       POST /admin/moderation/{ad_id}/decision
GET  /admin/metrics          POST /admin/ranking/run
GET  /health
```
Errors use a consistent envelope `{code, message, details}`. Auth: JWT bearer. Reviewer identity is never exposed to ad owners.

## 8. ML components

### MVP (must work end to end)

**A. Ranking from comparisons.** Convert each valid task to pairwise outcomes: best beats the other 4, the 3 non-selected beat worst (7 pairs). Fit a Bradley-Terry model with per-reviewer weights as sample weights, with a Gaussian prior for stability, and report an uncertainty per ad (sigma, or bootstrap). Normalize to 0 to 100. Run as a batch job, triggered manually and every N new valid tasks. A small custom MM or gradient fit with numpy/scipy is fine, or the `choix` library (verify it installs and behaves). Note for the report: pairs from one 5-set are not independent. Plackett-Luce style likelihood is more principled, and is a good STRETCH.

**B. Reviewer reliability and weighting.** Simple, defensible version of the Raykar et al. (2010) idea: weight = function of (accuracy on gold comparisons, agreement with leave-one-out consensus on shared ads), shrunk toward a default for low-volume reviewers. Gold comparisons: admin-curated pairs with an obvious ordering (a polished ad against a deliberately broken one), injected into some tasks. Reviewers failing gold repeatedly have rewards withheld and tasks flagged.

**C. Learned quality predictor (this is the "trained AI auditor", objective O3).**
- Frozen CLIP image encoder (e.g. an `open_clip` or Hugging Face ViT-B/32 checkpoint; confirm license and download works). Cache embeddings per ad.
- Small MLP head trained with a **pairwise ranking loss** on the comparisons (target: the ranking score from A, or directly from weighted pairs).
- **Split by ad, not by comparison**, to avoid leakage.
- Baselines to report: random, simple heuristics (contrast, saturation, edge density, text area), zero-shot CLIP prompt scoring.
- Metrics: held-out pairwise accuracy, Kendall tau against the human ranking score, with confidence intervals. With little data, expect wide intervals and say so.
- Save model artifacts under `ml/artifacts/` with a `model_version` string. Training script must be reproducible: `python -m ml.train --config ml/config.yaml`.

**D. AI critique engine.** A multimodal LLM call (Anthropic API, key from env `ANTHROPIC_API_KEY`, model name from env `CRITIQUE_MODEL`, default a current Sonnet model) that receives the image, ad copy, declared audience, predicted score and percentile (from C), and when available the aggregated human tags and reasons for that ad. It returns structured JSON: strengths, weaknesses, concrete suggestions, perceived audience. The prompt must instruct the model to stay grounded in the provided signals and to say when evidence is thin. Mark every report `ai_generated: true`. If the predictor is not trained yet, produce the critique without a score and say so in the payload.

**E. Moderation filter.** Cheap pre-check on upload for explicit or irrelevant content (CLIP zero-shot prompts or an LLM vision check), producing `moderation_score`. Anything above threshold goes to the admin queue rather than being auto-published. No auto-ban.

### STRETCH (do not start before MVP is demoable)
- Feature-level diagnostics (gap G3): mask or edit one element at a time (blur text, crop logo) and report the predictor's score change.
- Plackett-Luce ranking and active selection of the next set by expected information gain.
- Text mining of reasons (themes, polarity).
- Graph-based Sybil and collusion detection over reviewer-ad co-occurrence.
- Audience-fit prediction as a second model output. This is an open team decision (Section 14). Cheap default: just show the aggregated `perceived_demographic` distribution, no ML.
- Multi-armed bandit traffic allocation beyond the simple uncertainty preference above.
- Copyrighted-logo detection.

## 9. Cold start (the real schedule risk)

Nothing works without reviews, and reviews need ads. The backend alone does not satisfy O3.
- Seed at least 30 to 50 ads at launch (team-made ads plus a few from a public ad dataset, for example the Hussain et al. 2017 dataset, **check access terms and license before using**).
- Run a pilot with classmates and friends starting by 31 December. Target a few hundred valid tasks at minimum.
- Provide a `scripts/seed.py` that creates users, ads and optional synthetic reviewers so the pipeline can be tested before real data arrives. **Synthetic reviews must be flagged `is_synthetic` and excluded from any reported evaluation.** Never present simulated data as real.

## 10. Anti-abuse (MVP level)

Minimum task time, daily caps, gold checks, own-ad exclusion, rate limits, one account per email, reviewer weighting (B), flag-and-review workflow, ledger clawbacks. Sybil graph detection is STRETCH. Be honest in the report that the MVP reduces, not eliminates, gaming.

## 11. Architecture defaults (ASSUMPTION, override if the repo already decides)

- Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic migrations.
- SQLite for local dev, PostgreSQL via `docker-compose` for deployment. Keep SQL portable.
- Local file storage for images under `storage/ads/` behind an interface so it can swap to S3-style storage.
- Background jobs: start simple (APScheduler or FastAPI background tasks, plus CLI commands). No Celery unless needed.
- ML code in a separate `ml/` package imported by the API, never trained inside a request.
- Config through environment variables and one `config.py`. No secrets in git. Provide `.env.example`.
- Tests with pytest: ledger invariants, task validity rules, set generation, ranking on synthetic data with a known ground-truth order (the fitted order should recover it), API happy paths.
- CORS configured for the frontend dev origin.
- Frontend: use the framework already in the repo. If there is none, React with Vite is the default.

## 12. Build plan (28 Dec to 4 Jan)

| Day | Backend | Data and ML |
|---|---|---|
| 28 Dec | Repo audit, `STATUS.md`, schema and migrations, auth, ledger | Define seed plan |
| 29 Dec | Ad upload, task generator, task submit, token rules, wire frontend | Collect and prepare seed ads |
| 30 Dec | Ranking job (A), reliability and gold (B), ad report endpoint | Pilot link ready |
| 31 Dec | Moderation queue (E), admin metrics, flags | **Pilot starts, begin collecting real reviews** |
| 1 Jan | Critique engine (D), revision flow | Train predictor v0 (C), baselines |
| 2 Jan | Wire AI report into upload flow, tests, Docker | Evaluate on held-out ads |
| 3 Jan | Freeze features, README, demo script, bug fixes | Final numbers for the report |
| 4 Jan | Deadline buffer, no new features | |

If behind schedule, cut in this order: stretch items, then E (manual moderation instead), then revision flow, then C (ship ranking plus LLM critique and describe C honestly as future work). Never cut A and the review loop.

## 13. Evaluation and demo

Report these, honestly, with sample sizes:
- Number of ads, valid tasks, active reviewers; median review turnaround time.
- Inter-reviewer agreement on shared sets (split-half reliability of the ranking).
- Best-worst versus a small rubric-only comparison, if the team collects both (supports the Kiritchenko and Mohammad claim on our own data). STRETCH.
- Predictor: held-out pairwise accuracy and Kendall tau versus baselines, with confidence intervals.
- Improvement: for revised ads, change in ranking score and AI score between version 1 and 2.

**Demo script (5 minutes):** sign up, upload an ad and watch tokens drop, receive an instant AI report, review a 5-ad set and earn a token, show the ranking page with uncertainty, show reviewer reliability and a gold failure, show the admin metrics view.

## 14. Honesty rules and open questions

**Rules for code and docs:** do not fabricate metrics, dataset sources or library capabilities. Say what was trained versus what is prompted. Label synthetic data. If something cannot be verified, say so.

**Ask the human, in one batch:**
1. What exists in the repo today, and what is the frontend framework?
2. Is there an existing DB or schema we must keep?
3. How many people can realistically review during the pilot, and when does it start?
4. Where must this run for the demo (laptop, college server, cloud)? Is there an Anthropic API key and budget?
5. Team decision pending: add an audience-fit prediction output, or keep scope tight? (Default: keep scope tight.)
6. Is the dataset license check for seed ads done?

## 15. Source papers (for citations in docs)

Hussain et al. 2017 (automatic ad understanding); Kiritchenko and Mohammad 2017 (best-worst scaling); Li and Zhang 2024 (computer vision in advertising research); Raykar et al. 2010 (learning from crowds); Xiao, Dorfler, van der Schaar 2014 (incentive design in peer review); Ghosh, Kale, McAfee (crowd moderation); Soltan 2023 (multimodal LLM ad evaluation); Tocchetti et al. 2022 (gamified crowdsourcing); Negahban, Oh, Shah (Rank Centrality); Settles 2009 (active learning); Radford et al. 2021 (CLIP). **The deck's reference list has errors in authors, years and venues for several entries. Verify every citation by DOI before putting it in any generated document.**
