"""One call to Gemini that returns JSON. Without GEMINI_API_KEY nothing is sent."""

import base64
import json
import logging
import urllib.request

from app.config import get_settings

URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"
log = logging.getLogger("uvicorn.error")


class GeminiError(Exception):
    pass


def enabled() -> bool:
    return bool(get_settings().gemini_api_key)


def model() -> str:
    settings = get_settings()
    return settings.critique_model or settings.gemini_default_model


def generate_json(system: str, prompt: str, image: bytes, content_type: str) -> dict:
    settings = get_settings()
    picture = {"mime_type": content_type, "data": base64.b64encode(image).decode()}
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"parts": [{"text": prompt}, {"inline_data": picture}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }
    request = urllib.request.Request(
        URL.format(model()),
        data=json.dumps(body).encode(),
        # In a header, so the key never appears in a logged URL.
        headers={"Content-Type": "application/json", "x-goog-api-key": settings.gemini_api_key},
    )
    try:
        with urllib.request.urlopen(request, timeout=settings.gemini_timeout_seconds) as response:
            reply = json.load(response)
        parts = reply["candidates"][0]["content"]["parts"]
        result = json.loads("".join(part.get("text", "") for part in parts))
        if not isinstance(result, dict):
            raise ValueError("reply is not a JSON object")
    except (OSError, ValueError, KeyError, IndexError, TypeError) as error:
        log.warning("Gemini call failed: %s", error)
        raise GeminiError from None
    return result
