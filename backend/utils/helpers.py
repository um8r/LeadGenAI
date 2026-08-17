"""Small shared helpers used across services."""
import json
import logging
import re
from typing import Any
from urllib.parse import urlparse

logger = logging.getLogger("leadgenai")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")


def safe_json_loads(text: str, default: Any):
    """Parse JSON, tolerating Claude occasionally wrapping output in
    markdown code fences. Never raises - falls back to `default`."""
    if not text:
        return default
    cleaned = text.strip()
    cleaned = re.sub(r"^```(json)?", "", cleaned.strip())
    cleaned = re.sub(r"```$", "", cleaned.strip())
    try:
        return json.loads(cleaned)
    except (json.JSONDecodeError, TypeError):
        logger.warning("Failed to parse JSON from AI response; using default.")
        return default


def is_valid_url(url: str) -> bool:
    if not url:
        return False
    try:
        parsed = urlparse(url if "://" in url else f"https://{url}")
        return bool(parsed.netloc)
    except ValueError:
        return False


def normalize_url(url: str) -> str:
    if not url:
        return ""
    if "://" not in url:
        return f"https://{url}"
    return url
