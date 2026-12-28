"""Turn an uploaded file into a safe, reasonably small image."""

import io

from PIL import Image, ImageOps, UnidentifiedImageError

from app.config import get_settings
from app.errors import ApiError

FORMATS = ("PNG", "JPEG", "WEBP", "GIF")


def process(data: bytes) -> tuple[bytes, str]:
    """Return (bytes, content type). Re-encoding drops metadata such as GPS location."""
    settings = get_settings()
    if len(data) > settings.max_image_bytes:
        limit = settings.max_image_bytes // (1024 * 1024)
        raise ApiError(413, "IMAGE_TOO_LARGE", f"Images must be under {limit} MB.")
    invalid = ApiError(422, "INVALID_IMAGE", "Upload a PNG, JPG, WebP or GIF image.")
    try:
        image = Image.open(io.BytesIO(data), formats=FORMATS)
        if image.width * image.height > 40_000_000:
            raise invalid
        image = ImageOps.exif_transpose(image)
        image.thumbnail((settings.max_image_side, settings.max_image_side))
        if image.mode not in ("RGB", "RGBA"):
            image = image.convert("RGBA")
        out = io.BytesIO()
        image.save(out, "WEBP", quality=88)
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        raise invalid from None
    return out.getvalue(), "image/webp"
