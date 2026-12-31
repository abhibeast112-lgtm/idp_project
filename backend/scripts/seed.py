"""Demo data for local development. Everything created here is flagged is_synthetic.

    python -m scripts.seed              add the demo users, ads and reviews
    python -m scripts.seed --redraw     replace the old plain demo pictures with mock ads
"""

import io
import random
import secrets
import sys
from datetime import timedelta

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from sqlalchemy import select

from app import images, ledger, ranking
from app.config import get_settings
from app.db import SessionLocal
from app.models import Ad, AdAnnotation, AdImage, Task, TaskItem, User, now
from app.security import hash_password

DEMO_PASSWORD = "demo-password"  # local only; the script refuses to run in production
N_REVIEWERS = 8
TASKS_EACH = 8
# (category, brand, headline, button, background, accent). All brands are made up.
BRANDS = [
    ("Tech", "Humlet", "Silence, on demand.", "Shop earbuds", "#101820", "#f2aa4c"),
    ("Fashion", "Tarmac & Co", "Walk the long way home.", "See sneakers", "#f4efe6", "#b23a2b"),
    ("Food & Drink", "Drowsy Fox", "Cold brew. Warm mornings.", "Order a crate", "#3b2418", "#f3c98b"),
    ("Fitness", "Matterhaus", "A mat that stays put.", "Start stretching", "#dcebe3", "#1f6f54"),
    ("E-Commerce", "Basketly", "Weekend sale: 30% off.", "Grab deals", "#ffdd4a", "#1b1b3a"),
    ("Education", "Quillpath", "Learn Excel in 20 nights.", "Join free", "#1d3557", "#a8dadc"),
    ("SaaS", "Tallyloop", "Invoices that chase themselves.", "Try it free", "#f7f7ff", "#5b3df5"),
    ("Other", "Paw Parade", "Weekend dog walks, sorted.", "Book a walk", "#ffe3e0", "#7a2e4d"),
    ("Tech", "Voltnest", "One charger, five devices.", "Buy now", "#e8f1ff", "#1456d9"),
    ("Fashion", "Loomly", "Cotton that breathes in May.", "Shop summer", "#7d9d8c", "#fff8e7"),
    ("Food & Drink", "Grain Theory", "Breakfast in four minutes.", "Taste it", "#f6d7a7", "#5c3d00"),
    ("Fitness", "Sprintlab", "Run your first 5K.", "Get the plan", "#0b0c10", "#c5f82a"),
    ("E-Commerce", "Nookstore", "Small desk? Big ideas.", "Shop desks", "#efe1d1", "#35524a"),
    ("Education", "Lingo Lane", "Speak French by summer.", "First lesson free", "#fff1f0", "#d7263d"),
    ("SaaS", "Crewboard", "Stand-ups without the standing.", "Start a board", "#0f2a2e", "#5eead4"),
    ("Other", "Greenkeep", "Plants that forgive you.", "Pick a plant", "#e9f5db", "#386641"),
]
VARIANTS = 2  # two layouts per brand


def picture(number: int, broken: bool = False) -> bytes:
    """A simple mock ad. The number picks the brand and the layout."""
    _, brand, headline, button, background, accent = BRANDS[number % len(BRANDS)]
    rng = random.Random(number)
    image = Image.new("RGB", (800, 600), background)
    draw = ImageDraw.Draw(image)

    def font(size):
        return ImageFont.load_default(size=size)

    words, lines = headline.split(), [""]
    for word in words:
        trial = f"{lines[-1]} {word}".strip()
        if draw.textlength(trial, font=font(58)) > 480 and lines[-1]:
            lines.append(word)
        else:
            lines[-1] = trial

    centred = (number // len(BRANDS)) % 2 == 1
    x = 400 if centred else 60
    anchor = "ma" if centred else "la"
    if centred:
        draw.rectangle((0, 0, 800, 14), fill=accent)
    else:
        cx, cy, radius = 660, rng.randrange(230, 330), rng.randrange(95, 125)
        draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=accent)
        draw.text((cx, cy), brand[0], fill=background, font=font(110), anchor="mm")

    draw.text((x, 56), brand.upper(), fill=accent, font=font(30), anchor=anchor)
    for row, line in enumerate(lines):
        draw.text((x, 170 + row * 72), line, fill=accent if centred else _ink(background), font=font(58), anchor=anchor)

    width = draw.textlength(button, font=font(28)) + 56
    left = x - width / 2 if centred else x
    draw.rounded_rectangle((left, 450, left + width, 508), radius=29, fill=accent)
    draw.text((left + width / 2, 479), button, fill=background, font=font(28), anchor="mm")
    draw.text((400, 570), "Mock ad for a made-up brand", fill=_ink(background), font=font(18), anchor="mm")

    if broken:  # the attention check: obviously worse than anything else
        image = image.filter(ImageFilter.GaussianBlur(14))
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


def _ink(background: str) -> str:
    red, green, blue = (int(background[i : i + 2], 16) for i in (1, 3, 5))
    return "#111111" if red * 0.299 + green * 0.587 + blue * 0.114 > 140 else "#ffffff"


def describe(number: int) -> dict:
    category, brand, headline, _, _, _ = BRANDS[number % len(BRANDS)]
    letter = "ABCDEFGH"[number // len(BRANDS)]
    return {"title": f"{brand} {letter}", "category": category, "copy_text": headline,
            "declared_audience": "Demo audience"}


def new_user(session, handle: str, password_hash: str) -> User:
    user = User(email=f"{handle}@example.com", handle=handle, password_hash=password_hash, is_synthetic=True)
    session.add(user)
    session.flush()
    ledger.apply(session, user, get_settings().signup_tokens, "signup", "user", user.id)
    return user


def new_ad(session, owner: User, number: int, broken=False) -> Ad:
    data, content_type = images.process(picture(number, broken))
    fields = describe(number)
    if broken:
        fields["title"] = f"Broken check ad ({fields['title']})"
    ad = Ad(
        owner_id=owner.id,
        image_key=secrets.token_urlsafe(24),
        status="live",
        is_gold_bad=broken,
        is_synthetic=True,
        **fields,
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

    ads = [new_ad(session, owner, number) for number in range(len(BRANDS) * VARIANTS)]
    for number in (0, 1):
        new_ad(session, owner, number, broken=True)

    # Each ad gets a hidden quality so simulated picks are consistent, not pure noise.
    quality = {ad.id: rng.gauss(0, 1) for ad in ads}
    for n in range(N_REVIEWERS):
        reviewer = new_user(session, f"demo_reviewer{n + 1}", password_hash)
        for t in range(TASKS_EACH):
            chosen = rng.sample(ads, max(get_settings().round_sizes))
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


def redraw(session) -> int:
    """Swap the old plain demo pictures for mock ads, keeping the reviews already collected."""
    old = session.scalars(
        select(Ad).where(Ad.is_synthetic.is_(True), Ad.copy_text.like("Demo copy for %")).order_by(Ad.id)).all()
    for number, ad in enumerate(old):
        data, content_type = images.process(picture(number, ad.is_gold_bad))
        stored = session.get(AdImage, ad.id)
        stored.data, stored.content_type = data, content_type
        fields = describe(number % (len(BRANDS) * VARIANTS))
        if ad.is_gold_bad:
            fields["title"] = f"Broken check ad ({fields['title']})"
        for name, value in fields.items():
            setattr(ad, name, value)
        # A new address, so browsers do not keep showing the cached old picture.
        ad.image_key = secrets.token_urlsafe(24)
    session.commit()
    return len(old)


def main():
    if get_settings().environment == "production":
        raise SystemExit("Refusing to add demo data to a production database.")
    with SessionLocal() as session:
        if "--redraw" in sys.argv[1:]:
            print(f"Redrew {redraw(session)} demo ads.")
        elif seed(session, random.Random(42)):
            ranking.run(session)
            print(f"Added demo data. Log in as demo@example.com / {DEMO_PASSWORD}")
        else:
            print("Demo data is already there.")


if __name__ == "__main__":
    main()
