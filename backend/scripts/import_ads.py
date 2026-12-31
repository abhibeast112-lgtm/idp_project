"""Load the team's seed ads from a folder, at no token cost.

    python -m scripts.import_ads ../seed_ads

The folder holds the images and ads.csv with the columns
file,title,category,copy_text,audience,broken ("yes" marks a check ad).
Safe to run again: titles already imported are skipped.
"""

import csv
import secrets
import sys
from pathlib import Path

from sqlalchemy import select

from app import images
from app.config import get_settings
from app.db import SessionLocal
from app.errors import ApiError
from app.models import Ad, AdImage, User
from app.security import hash_password

TEAM_HANDLE = "mirage_team"


def read_rows(folder: Path) -> list[dict]:
    """Check every row before anything is written, and report all problems together."""
    csv_path = folder / "ads.csv"
    if not csv_path.is_file():
        raise ValueError(f"No ads.csv in {folder}")
    with csv_path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))

    problems, titles = [], set()
    categories = get_settings().categories
    for line, row in enumerate(rows, start=2):
        row = {key: (value or "").strip() for key, value in row.items() if key}
        title, name = row.get("title", ""), row.get("file", "")
        path = folder / name
        if not title or len(title) > 100:
            problems.append(f"line {line}: title is missing or over 100 characters")
        elif title in titles:
            problems.append(f"line {line}: title '{title}' is used twice")
        titles.add(title)
        if row.get("category") not in categories:
            problems.append(f"line {line}: category must be one of {', '.join(categories)}")
        if not name or not path.is_file():
            problems.append(f"line {line}: image '{name}' not found")
        else:
            try:
                row["image"] = images.process(path.read_bytes())
            except ApiError as error:
                problems.append(f"line {line}: {name}: {error.message}")
        rows[line - 2] = row
    if problems:
        raise ValueError("\n".join(problems))
    return rows


def import_folder(session, folder: Path) -> tuple[int, int]:
    """Return (added, skipped)."""
    rows = read_rows(folder)
    team = session.scalar(select(User).where(User.handle == TEAM_HANDLE))
    if team is None:
        # Nobody logs in as this account, so its password is random and discarded.
        team = User(
            email="team@mirage.invalid",
            handle=TEAM_HANDLE,
            password_hash=hash_password(secrets.token_urlsafe(32)),
        )
        session.add(team)
        session.flush()

    existing = set(session.scalars(select(Ad.title).where(Ad.owner_id == team.id)))
    added = 0
    for row in rows:
        if row["title"] in existing:
            continue
        data, content_type = row["image"]
        ad = Ad(
            owner_id=team.id,
            title=row["title"],
            category=row["category"],
            copy_text=row.get("copy_text", "")[:1000],
            declared_audience=row.get("audience", "")[:200],
            image_key=secrets.token_urlsafe(24),
            status="live",
            is_gold_bad=row.get("broken", "").lower() == "yes",
        )
        session.add(ad)
        session.flush()
        session.add(AdImage(ad_id=ad.id, content_type=content_type, data=data))
        added += 1
    session.commit()
    return added, len(rows) - added


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m scripts.import_ads <folder>")
    try:
        with SessionLocal() as session:
            added, skipped = import_folder(session, Path(sys.argv[1]))
    except ValueError as error:
        raise SystemExit(f"Nothing imported.\n{error}")
    print(f"Added {added} ads, skipped {skipped} already imported.")


if __name__ == "__main__":
    main()
