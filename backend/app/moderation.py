"""Pre-publish check (spec section 8E)."""


def review_image(data: bytes) -> tuple[str, float | None]:
    """Return (status, score). Not built yet, so every upload goes live unscored."""
    return "live", None
