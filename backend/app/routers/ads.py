import secrets

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session, undefer

from app import images, ledger, moderation, reports, task_sets
from app.config import get_settings
from app.db import get_session
from app.errors import ApiError
from app.models import Ad, AdImage, User
from app.schemas import AdOut, MetaOut, ReportOut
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


@router.post("/ads", response_model=AdOut, status_code=201)
def upload_ad(
    image: UploadFile = File(),
    title: str = Form(min_length=1, max_length=100),
    category: str = Form(),
    copy_text: str = Form("", max_length=1000),
    declared_audience: str = Form("", max_length=200),
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
):
    settings = get_settings()
    if category not in settings.categories:
        raise ApiError(422, "VALIDATION_ERROR", "Unknown category.")
    if not title.strip():
        raise ApiError(422, "VALIDATION_ERROR", "Title is required.")
    data, content_type = images.process(image.file.read(settings.max_image_bytes + 1))
    status, score = moderation.review_image(data)

    ad = Ad(
        owner_id=user.id,
        title=title.strip(),
        category=category,
        copy_text=copy_text.strip(),
        declared_audience=declared_audience.strip(),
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
    return ad


@router.get("/me/ads", response_model=list[AdOut])
def my_ads(user: User = Depends(current_user), session: Session = Depends(get_session)):
    query = select(Ad).where(Ad.owner_id == user.id, Ad.status != "removed").order_by(Ad.id.desc())
    counts = task_sets.comparison_counts(session)
    ads = [AdOut.model_validate(ad) for ad in session.scalars(query)]
    for ad in ads:
        ad.n_reviews = counts.get(ad.id, 0)
    return ads


@router.get("/ads/{ad_id}", response_model=AdOut)
def get_ad(ad_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    return owned_ad(session, ad_id, user)


@router.get("/ads/{ad_id}/report", response_model=ReportOut)
def report(ad_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    return reports.build(session, owned_ad(session, ad_id, user))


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
