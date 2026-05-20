"""Shared Google Gen AI SDK client (replaces deprecated google.generativeai)."""
from functools import lru_cache

from google import genai
from google.genai.errors import ClientError

from backend.config import settings


@lru_cache(maxsize=1)
def get_gemini_client() -> genai.Client:
    return genai.Client(api_key=settings.GOOGLE_API_KEY)


def is_rate_limit_error(exc: Exception) -> bool:
    if isinstance(exc, ClientError):
        code = getattr(exc, "code", None)
        if code in (429, "429", "RESOURCE_EXHAUSTED"):
            return True
        message = str(exc).upper()
        return "429" in message or "RESOURCE_EXHAUSTED" in message or "RATE" in message
    return False
