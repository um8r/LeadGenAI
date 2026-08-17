"""Lightweight, respectful website scraper.

Only fetches publicly accessible pages, checks robots.txt before fetching,
uses a short timeout, and never attempts to bypass logins, CAPTCHAs, or
anti-bot protections. If a site can't be fetched, we degrade gracefully
instead of crashing the pipeline.
"""
from __future__ import annotations

import logging
import urllib.robotparser as robotparser
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from backend.utils.helpers import is_valid_url, normalize_url

logger = logging.getLogger("leadgenai")

USER_AGENT = "LeadGenAI-Bot/1.0 (+respects robots.txt; research use only)"
TIMEOUT_SECONDS = 8.0


def _allowed_by_robots(url: str) -> bool:
    try:
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        rp = robotparser.RobotFileParser()
        rp.set_url(robots_url)
        rp.read()
        return rp.can_fetch(USER_AGENT, url)
    except Exception:
        # If robots.txt can't be read, default to allowing a single
        # lightweight GET of the homepage rather than blocking entirely.
        return True


def fetch_company_website(url: str) -> dict:
    """Fetch a company's homepage text content.

    Returns {"success": bool, "text": str, "urls_used": [str], "error": str|None}
    Never raises - website failures must not crash the whole pipeline.
    """
    result = {"success": False, "text": "", "urls_used": [], "error": None}

    if not is_valid_url(url):
        result["error"] = "Invalid or missing website URL."
        return result

    url = normalize_url(url)

    if not _allowed_by_robots(url):
        result["error"] = "Blocked by robots.txt."
        return result

    try:
        headers = {"User-Agent": USER_AGENT}
        with httpx.Client(timeout=TIMEOUT_SECONDS, follow_redirects=True, headers=headers) as client:
            response = client.get(url)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")

            for tag in soup(["script", "style", "noscript"]):
                tag.decompose()

            text = " ".join(soup.get_text(separator=" ").split())
            result["success"] = True
            result["text"] = text[:6000]  # keep prompts/cost bounded
            result["urls_used"] = [url]
            return result
    except httpx.HTTPStatusError as exc:
        result["error"] = f"Website returned HTTP {exc.response.status_code}."
    except httpx.TimeoutException:
        result["error"] = "Website request timed out."
    except httpx.RequestError as exc:
        result["error"] = f"Website unavailable: {exc}"
    except Exception as exc:  # pragma: no cover - defensive catch-all
        logger.error("Unexpected scraping error for %s: %s", url, exc)
        result["error"] = "Unexpected error while fetching website."

    return result
