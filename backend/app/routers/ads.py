import secrets

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session, undefer

from app import critique, feed, gemini, images, ledger, moderation, reports, task_sets
from app.config import get_settings
from app.daily import require_daily
from app.db import get_session
from app.errors import ApiError
from app.models import Ad, AdImage, User
from app.schemas import AdOut, CritiqueOut, MetaOut, PreviousOut, ReportOut
from app.security import current_user

router = APIRouter()

NOT_FOUND = ApiError(404, "NOT_FOUND", "Ad not found.")


def owned_ad(session: Session, ad_id: int, user: User) -> Ad:
    ad = session.get(Ad, ad_id)
    # Same answer for "missing" and "not yours", so ids reveal nothing.
    if ad is None or ad.status == "removed" or (ad.owner_id != user.id and user.role != "admin"):
        raise NOT_FOUND
    return ad


@router.get("/meta", response_model=MetaOut)
def meta():
    return MetaOut.model_validate(get_settings(), from_attributes=True)


class Upload:
    """The form fields shared by a new ad and a revised one."""

    def __init__(
        self,
        image: UploadFile = File(),
        title: str = Form(min_length=1, max_length=100),
        category: str = Form(),
        copy_text: str = Form("", max_length=1000),
        declared_audience: str = Form("", max_length=200),
    ):
        self.image, self.title, self.category = image, title.strip(), category
        self.copy_text, self.declared_audience = copy_text.strip(), declared_audience.strip()


def publish(
    session: Session, user: User, upload: Upload, background: BackgroundTasks, parent_ad_id: int | None = None
) -> Ad:
    settings = get_settings()
    if upload.category not in settings.categories:
        raise ApiError(422, "VALIDATION_ERROR", "Unknown category.")
    if not upload.title:
        raise ApiError(422, "VALIDATION_ERROR", "Title is required.")
    data, content_type = images.process(upload.image.file.read(settings.max_image_bytes + 1))
    # Checked before the image is sent anywhere, so a broke account cannot use up the AI quota.
    if user.token_balance < settings.post_ad_cost:
        raise ApiError(402, "INSUFFICIENT_TOKENS", "You do not have enough tokens.")
    status, score = moderation.review_image(data, content_type, upload.copy_text)

    ad = Ad(
        owner_id=user.id,
        parent_ad_id=parent_ad_id,
        title=upload.title,
        category=upload.category,
        copy_text=upload.copy_text,
        declared_audience=upload.declared_audience,
        image_key=secrets.token_urlsafe(24),
        status=status,
        moderation_score=score,
        is_synthetic=user.is_synthetic,
    )
    session.add(ad)
    session.flush()
    session.add(AdImage(ad_id=ad.id, content_type=content_type, data=data))
    ledger.apply(session, user, -settings.post_ad_cost, "post_ad", "ad", ad.id)
    session.commit()
    if ad.status == "live" and gemini.enabled():
        background.add_task(critique.generate_in_new_session, session.get_bind(), ad.id)
    return ad


@router.post("/ads", response_model=AdOut, status_code=201)
def upload_ad(
    background: BackgroundTasks,
    upload: Upload = Depends(),
    user: User = Depends(require_daily),
    session: Session = Depends(get_session),
):
    return publish(session, user, upload, background)


@router.post("/ads/{ad_id}/revise", response_model=AdOut, status_code=201)
def revise_ad(
    ad_id: int,
    background: BackgroundTasks,
    upload: Upload = Depends(),
    user: User = Depends(require_daily),
    session: Session = Depends(get_session),
):
    parent = owned_ad(session, ad_id, user)
    if parent.owner_id != user.id:
        raise NOT_FOUND
    return publish(session, user, upload, background, parent.id)


@router.get("/me/ads", response_model=list[AdOut])
def my_ads(user: User = Depends(require_daily), session: Session = Depends(get_session)):
    query = select(Ad).where(Ad.owner_id == user.id, Ad.status != "removed").order_by(Ad.id.desc())
    counts = task_sets.comparison_counts(session)
    ads = [AdOut.model_validate(ad) for ad in session.scalars(query)]
    real = feed.real_comparisons(session, [ad.id for ad in ads])
    for ad in ads:
        ad.n_reviews = counts.get(ad.id, 0)
        ad.feed_comparisons = real.get(ad.id, 0)
    return ads


@router.get("/ads/{ad_id}", response_model=AdOut)
def get_ad(ad_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    return owned_ad(session, ad_id, user)


@router.get("/ads/{ad_id}/report", response_model=ReportOut)
def report(ad_id: int, user: User = Depends(require_daily), session: Session = Depends(get_session)):
    ad = owned_ad(session, ad_id, user)
    result = reports.build(session, ad)
    result.critique = critique.current(session, ad, result)
    parent = ad.parent_ad_id and session.get(Ad, ad.parent_ad_id)
    if parent:
        result.previous = PreviousOut(id=parent.id, title=parent.title, score=reports.latest_score(session, parent))
    return result


@router.post("/ads/{ad_id}/critique", response_model=CritiqueOut)
def refresh_critique(ad_id: int, user: User = Depends(require_daily), session: Session = Depends(get_session)):
    ad = owned_ad(session, ad_id, user)
    if ad.status != "live":
        raise ApiError(409, "NOT_LIVE", "The critique is available once the ad is live.")
    return critique.generate(session, ad)


@router.delete("/ads/{ad_id}", status_code=204)
def delete_ad(ad_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    # Kept in the database because past reviews refer to it. No token refund.
    owned_ad(session, ad_id, user).status = "removed"
    session.commit()


@router.get("/images/{image_key}")
def image(image_key: str, session: Session = Depends(get_session)):
    query = (
        select(AdImage)
        .join(Ad, Ad.id == AdImage.ad_id)
        .where(Ad.image_key == image_key, Ad.status != "removed")
        .options(undefer(AdImage.data))
    )
    stored = session.scalar(query)
    if stored is None:
        raise NOT_FOUND
    headers = {"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff"}
    return Response(stored.data, media_type=stored.content_type, headers=headers)
