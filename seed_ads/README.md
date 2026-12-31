# Seed ads

Put the team's ad images in this folder and add one line per image to `ads.csv`.

| Column | What to write |
|---|---|
| file | Image file name, e.g. `coffee1.png` (PNG, JPG, WebP or GIF, under 5 MB) |
| title | A unique name. Reviewers never see it |
| category | E-Commerce, Food & Drink, Fashion, Tech, SaaS, Fitness, Education or Other |
| copy_text | The ad's text. Reviewers see it |
| audience | Who it is aimed at. Reviewers see it |
| broken | `yes` for a deliberately bad ad used to check reviewers, otherwise leave empty |

Wrap a value in double quotes if it contains a comma.

Aim for 30-50 normal ads and 3-5 broken ones, with at least 5 per category you use.
Only use images your team made or has permission to use.

Then run, from `backend/`:

    .venv/bin/alembic upgrade head
    .venv/bin/python -m scripts.import_ads ../seed_ads
