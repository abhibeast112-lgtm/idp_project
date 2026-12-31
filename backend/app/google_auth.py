"""Checks the ID token that the "Continue with Google" button hands to the browser."""

import logging

from google.auth.exceptions import GoogleAuthError, TransportError
from google.auth.transport import requests
from google.oauth2 import id_token

from app.config import get_settings
from app.errors import ApiError

log = logging.getLogger("uvicorn.error")


def verify(credential: str) -> dict:
    """The token's claims, or an error. Signature, expiry, audience and issuer are checked."""
    client_id = get_settings().google_client_id
    if not client_id:
        raise ApiError(403, "GOOGLE_OFF", "Google sign-in is not set up.")
    try:
        claims = id_token.verify_oauth2_token(credential, requests.Request(), client_id)
    except TransportError:
        log.exception("Could not fetch Google's signing keys")
        raise ApiError(502, "GOOGLE_UNREACHABLE", "Could not reach Google. Try again.") from None
    except (ValueError, GoogleAuthError):
        raise ApiError(401, "BAD_GOOGLE_TOKEN", "Google sign-in failed. Try again.") from None
    if not claims.get("email_verified") or not claims.get("email") or not claims.get("sub"):
        raise ApiError(403, "EMAIL_NOT_VERIFIED", "Your Google account has no verified email.")
    return claims


def owns_email(claims: dict) -> bool:
    """Whether Google itself runs this mailbox, so it may open an existing account."""
    return claims["email"].lower().endswith("@gmail.com") or bool(claims.get("hd"))
