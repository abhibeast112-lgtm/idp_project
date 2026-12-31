"""Demo data for local development. Everything created here is flagged is_synthetic.

    python -m scripts.seed
"""

import io
import random
import secrets
from datetime import timedelta

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from sqlalchemy import select

from app import images, ledger, ranking
from app.config import get_settings
from app.db import SessionLocal
from app.models import Ad, AdAnnotation, AdImage, Task, TaskItem, User, now
from app.security import hash_password

DEMO_PASSWORD = "demo-password"  # local only; the script refuses to run in production
N_ADS = 30
N_REVIEWERS = 8
TASKS_EACH = 8
# (category, product) pairs for the placeholder pictures.
PRODUCTS = [
    ("Tech", "Wireless earbuds"),
    ("Fashion", "Canvas sneakers"),
    ("Food & Drink", "Cold brew coffee"),
    ("Fitness", "Yoga mats"),
    ("E-Commerce", "Weekend sale"),
]


def picture(text: str, rng: random.Random, broken: bool = False) -> bytes:
    colour = tuple(rng.randrange(30, 200) for _ in range(3))
    image = Image.new("RGB", (800, 600), colour)
    draw = ImageDraw.Draw(image)
    draw.text((60, 200), text, fill="white", font=ImageFont.load_default(size=56))
    draw.text((60, 320), "DEMO AD - not a real campaign", fill="white", font=ImageFont.load_default(size=28))
    if broken:
        image = image.filter(ImageFilter.GaussianBlur(14))
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


def new_user(session, handle: str, password_hash: str) -> User:
    user = User(email=f"{handle}@example.com", handle=handle, password_hash=password_hash, is_synthetic=True)
    session.add(user)
    session.flush()
    ledger.apply(session, user, get_settings().signup_tokens, "signup", "user", user.id)
    return user


def new_ad(session, owner: User, title: str, category: str, rng, broken=False) -> Ad:
    data, content_type = images.process(picture(title, rng, broken))
    ad = Ad(
        owner_id=owner.id,
        title=title,
        category=category,
        copy_text=f"Demo copy for {title.lower()}.",
        declared_audience="Demo audience",
        image_key=secrets.token_urlsafe(24),
        status="live",
        is_gold_bad=broken,
        is_synthetic=True,
    )
    session.add(ad)
    session.flush()
    session.add(AdImage(ad_id=ad.id, content_type=content_type, data=data))
    return ad


def seed(session, rng: random.Random) -> bool:
    if session.scalar(select(User.id).where(User.handle == "demo")):
        return False
    password_hash = hash_password(DEMO_PASSWORD)
    new_user(session, "demo", password_hash)
    owner = new_user(session, "demo_owner", password_hash)

    ads = []
    for i in range(N_ADS):
        category, product = PRODUCTS[i % len(PRODUCTS)]
        ads.append(new_ad(session, owner, f"{product} #{i + 1}", category, rng))
    for i in range(2):
        new_ad(session, owner, f"Broken check ad #{i + 1}", "Other", rng, broken=True)

    # Each ad gets a hidden quality so simulated picks are consistent, not pure noise.
    quality = {ad.id: rng.gauss(0, 1) for ad in ads}
    for n in range(N_REVIEWERS):
        reviewer = new_user(session, f"demo_reviewer{n + 1}", password_hash)
        for t in range(TASKS_EACH):
            chosen = rng.sample(ads, get_settings().task_size)
            ranked = sorted(chosen, key=lambda ad: quality[ad.id] + rng.gauss(0, 0.7))
            worst, best = ranked[0], ranked[-1]
            served = now() - timedelta(minutes=(TASKS_EACH - t) * 5)
            task = Task(
                reviewer_id=reviewer.id,
                served_at=served,
                submitted_at=served + timedelta(seconds=30),
                duration_ms=30_000,
                best_ad_id=best.id,
                worst_ad_id=worst.id,
                best_reason="Simulated reason (demo data)",
                worst_reason="Simulated reason (demo data)",
                is_valid=True,
                is_synthetic=True,
            )
            session.add(task)
            session.flush()
            session.add_all(TaskItem(task_id=task.id, ad_id=ad.id, position=i) for i, ad in enumerate(chosen))
            for polarity, ad in (("best", best), ("worst", worst)):
                session.add(
                    AdAnnotation(
                        task_id=task.id,
                        ad_id=ad.id,
                        reviewer_id=reviewer.id,
                        polarity=polarity,
                        eyecatching=rng.randint(1, 3),
                        memorability=rng.randint(1, 3),
                        offensibility=rng.randint(-2, 0),
                        brand_inclusion=rng.randint(0, 3),
                        perceived_demographic=rng.sample(get_settings().demographics, 2),
                    )
                )
    session.commit()
    return True


def main():
    if get_settings().environment == "production":
        raise SystemExit("Refusing to add demo data to a production database.")
    with SessionLocal() as session:
        if seed(session, random.Random(42)):
            ranking.run(session)
            print(f"Added demo data. Log in as demo@example.com / {DEMO_PASSWORD}")
        else:
            print("Demo data is already there.")


if __name__ == "__main__":
    main()
