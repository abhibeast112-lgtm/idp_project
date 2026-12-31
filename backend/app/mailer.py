"""Send the sign-up code. "console" prints it (development), "brevo" emails it."""

import json
import logging
import urllib.error
import urllib.request

from app.config import get_settings
from app.errors import ApiError

log = logging.getLogger("uvicorn.error")
BREVO_URL = "https://api.brevo.com/v3/smtp/email"


def send_code(email: str, code: str) -> None:
    settings = get_settings()
    text = (
        f"Your MIRAGE sign-up code is {code}. It works for {settings.code_expire_minutes} minutes.\n\n"
        "If you did not ask for it, you can ignore this email."
    )
    if settings.email_backend == "console":
        log.warning("Sign-up code for %s: %s (no email sent)", email, code)
        return

    body = {
        "sender": {"name": "MIRAGE", "email": settings.email_from},
        "to": [{"email": email}],
        "subject": "Your MIRAGE sign-up code",
        "textContent": text,
    }
    request = urllib.request.Request(
        BREVO_URL,
        data=json.dumps(body).encode(),
        headers={
            "api-key": settings.brevo_api_key,
            "content-type": "application/json",
            "accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=15):
            pass
    except (urllib.error.URLError, TimeoutError) as error:
        detail = error.read().decode(errors="replace")[:300] if isinstance(error, urllib.error.HTTPError) else error
        log.error("Email to %s failed: %s", email, detail)
        raise ApiError(502, "EMAIL_FAILED", "We could not send the email. Please try again shortly.") from None
