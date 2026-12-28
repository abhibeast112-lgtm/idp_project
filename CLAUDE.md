# AdVit

Spec: `idp_context.md`. Current state and agreed changes to the spec: `STATUS.md`. Deadline: 4 January 2027.

## How to work (requested by Aradhya, applies to every session)
- Work in stages. Stop partway through a piece of work, explain what was done so far, and ask refinement questions before continuing.
- Stay on the `gugugaga` branch. Do not switch or create branches.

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
- All review tags are required. Sign-up needs an invite code (`INVITE_CODE`).
- Navbar: text logo, token count, log out.

## Commands
Frontend (repo root): `npm run dev`, `npm run lint`, `npm run build`

Backend (from `backend/`, Python 3.11 in `backend/.venv`):
- Test: `.venv/bin/python -m pytest`
- Migrate: `.venv/bin/alembic upgrade head`
- Run: `.venv/bin/uvicorn app.main:app --reload`
