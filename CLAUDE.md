# MIRAGE

The app is called MIRAGE (31 December 2026). The spec and file names such as `advit.db` still say AdVit.

Spec: `idp_context.md`. Current state and agreed changes to the spec: `STATUS.md`. Deadline: 4 January 2027.

## How to work (requested by Aradhya, applies to every session)
- Work in stages. Stop partway through a piece of work, explain what was done so far, and ask refinement questions before continuing.
- Stay on the `gugugaga` branch. Do not switch or create branches.
- Do not commit or push. Aradhya handles git (from 28 December 2026).

## Decisions
- Review is best/worst of 5 ads, replacing the star rating.
- SQLite locally, Render free PostgreSQL online, images stored in the database.
- One Render service serves both the API (under `/api`) and the built frontend.
- AI critique: Gemini free tier with a labelled template fallback.
- Images only. No audience-fit model. Team-made seed ads.
- Synthetic data is flagged `is_synthetic` and never reported as real.

- Categories are product types only: E-Commerce, Food & Drink, Fashion, Tech, SaaS, Fitness, Education, Other.
- Reviewers see image, copy text and audience; never title or owner.
- Uploads go live after an automatic check; only flagged ones wait for a teammate.
- Demographic tags: age bands (13-17, 18-24, 25-34, 35-49, 50+) plus interest groups.
- All review tags are required. Sign-up: details first, then a one-time code emailed to that address (Brevo in production, printed in the terminal locally). This replaced the shared invite code (31 December 2026).
- For now login is demo mode (31 December 2026): any email or name, no password. Auth work resumes once the app's email account exists. Production refuses to start with demo login on.
- "Continue with Google" is the main way to sign up (31 December 2026). Email-code sign-up is off in production until the app has its own email account.
- Navbar: text logo, token count, log out.
- Team ads are loaded with `scripts/import_ads.py`, free of token cost.
- Ad owners see reasons and tags only after 3 reviews.
- Reasons and tags unlock after written reasons from 3 different reviewers.
- Owners see a score out of 100 with its likely range.
- Broken-ad attention check: after 2 fails a reviewer earns nothing and is left out of ranking until an admin clears them.
- After the report page and deployment: replace the rule-of-thumb reviewer weight with a Chen et al. 2013 (Crowd-BT, doi:10.1145/2433396.2433420) style joint model.
- 1-2 January: experiment with labelled simulated spammers comparing no defence, the current rule and Crowd-BT.

### Daily and feed (31 December 2026; these override earlier review decisions)
- AI and ML come later: finish the whole website without them first.
- Daily: a 2-ad, then 3-ad, then 5-ad round. Only the 2-ad round asks for a written line per pick; no rubric tags. Each round earns 1 token (3 for the daily), at most 10 earned a day. Streak counts days. Resets at midnight India time.
- The app stays closed until the daily is done, unless there are not enough ads. Extra rounds are unlimited.
- Home page photos are stock pictures, not ads. Demo ads are drawn mock ads for made-up brands.
- Built (31 December 2026): a feed like Instagram plus LinkedIn. New posts enter review sets first and reach the feed after 10 comparisons. Posts show handle, up and down votes, comments up to 300 characters with no nesting, each costing 2 tokens with a warning first and no refund; a simple profile page with posts and stats; fake accounts marked Demo. No following yet. Votes never change the ranking score.

## Commands
Frontend (repo root): `npm run dev`, `npm run lint`, `npm run build`

Backend (from `backend/`, Python 3.11 in `backend/.venv`):
- Test: `.venv/bin/python -m pytest`
- Migrate: `.venv/bin/alembic upgrade head`
- Run: `.venv/bin/uvicorn app.main:app --reload`
