"""Thin wrapper around the Anthropic Claude API.

All AI calls in this project go through this module so there is one place
that handles missing API keys, timeouts, and malformed responses.
"""
from __future__ import annotations

import logging
from typing import Optional

from backend.config import get_settings
from backend.utils.helpers import safe_json_loads

logger = logging.getLogger("leadgenai")

CLAUDE_MODEL = "claude-sonnet-4-6"


class ClaudeUnavailableError(Exception):
    """Raised when Claude cannot be reached (no key, timeout, API error)."""


class ClaudeService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._client = None
        if self.settings.claude_configured:
            try:
                import anthropic
                self._client = anthropic.Anthropic(api_key=self.settings.anthropic_api_key)
            except Exception as exc:  # pragma: no cover - defensive
                logger.error("Failed to initialize Anthropic client: %s", exc)
                self._client = None

    @property
    def is_configured(self) -> bool:
        return self._client is not None

    def complete_json(self, system_prompt: str, user_prompt: str, max_tokens: int = 1000) -> Optional[dict]:
        """Call Claude, expecting a JSON object back. Returns None (never
        raises) if Claude is unconfigured or the call fails, so callers can
        fall back to a clearly-labeled rule-based/demo path instead of
        crashing the pipeline for one bad company."""
        if not self._client:
            raise ClaudeUnavailableError("ANTHROPIC_API_KEY is not configured.")
        try:
            response = self._client.messages.create(
                model=CLAUDE_MODEL,
                max_tokens=max_tokens,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
            )
            text_parts = [block.text for block in response.content if getattr(block, "type", "") == "text"]
            raw_text = "\n".join(text_parts)
            return safe_json_loads(raw_text, default=None)
        except Exception as exc:
            logger.error("Claude API call failed: %s", exc)
            raise ClaudeUnavailableError(str(exc)) from exc


claude_service = ClaudeService()
