import logging
import time
from typing import Callable, TypeVar

from google import genai

from app.config import get_settings

logger = logging.getLogger(__name__)
T = TypeVar("T")


def execute_with_gemini_failover(
    operation: Callable[[genai.Client], T],
    *,
    retries_per_key: int = 2,
) -> T:
    """Run a Gemini API call with retry and automatic failover to GEMINI_API_KEY_BACKUP."""
    settings = get_settings()
    keys = settings.gemini_api_keys
    if not keys:
        raise RuntimeError("No Gemini API key configured")

    last_err: Exception | None = None
    for key_idx, api_key in enumerate(keys):
        client = genai.Client(api_key=api_key)
        for attempt in range(1, retries_per_key + 1):
            try:
                return operation(client)
            except Exception as exc:
                last_err = exc
                logger.warning(
                    "Gemini call failed (key_index=%d, attempt=%d/%d): %s",
                    key_idx,
                    attempt,
                    retries_per_key,
                    exc,
                )
                if attempt < retries_per_key:
                    time.sleep(1.0 * attempt)
        if key_idx < len(keys) - 1:
            logger.warning("Switching to backup Gemini API key due to primary key failure.")

    raise RuntimeError(f"All Gemini API keys failed: {last_err}") from last_err
