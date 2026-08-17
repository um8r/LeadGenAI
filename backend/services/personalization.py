"""Agent 3 - Personalization Agent.

Generates a draft outreach message for qualified leads. The message must
be grounded only in facts actually discovered during research - it must
never invent company facts, employee names, revenue, technologies, or
achievements. All drafts require human approval before use (see the
approve-outreach endpoint); nothing here sends anything.
"""
from __future__ import annotations

import logging

from backend.schemas import PersonalizationAgentOutput, QualificationAgentOutput, ResearchAgentOutput
from backend.services.claude_service import claude_service, ClaudeUnavailableError

logger = logging.getLogger("leadgenai")

SYSTEM_PROMPT = """You are a B2B sales copywriter. Draft a short, personalized \
cold outreach email using ONLY the facts provided below about the company. \

STRICT RULES:
- Never invent company facts, employee names, revenue figures, technologies, \
  problems, or achievements that are not present in the provided research.
- If little or nothing specific is known about the company, write a more \
  general (but still relevant) message and do not fabricate specifics.
- Keep the tone professional, concise, and non-spammy. No hype, no ALL CAPS.

Respond with ONLY a JSON object matching exactly this schema, no prose, no \
markdown fences:
{
  "subject": string,
  "opening": string,
  "message": string,
  "value_proposition": string,
  "call_to_action": string
}"""


def _fallback_personalization(company: dict, research: ResearchAgentOutput) -> PersonalizationAgentOutput:
    company_name = company.get("company_name", "your company")
    has_facts = bool(research.relevant_facts or research.possible_pain_points)
    opening = (
        f"I came across {company_name} and wanted to reach out."
        if not has_facts else
        f"I've been looking into {company_name} and thought this might be relevant."
    )
    return PersonalizationAgentOutput(
        subject=f"Quick question for {company_name}",
        opening=opening,
        message=(
            "This is a template draft generated without AI analysis (no Claude API key "
            "configured). Please review and personalize before sending - no specific "
            "company claims have been made here to avoid inaccurate statements."
        ),
        value_proposition="Not generated - configure ANTHROPIC_API_KEY for AI-personalized value propositions.",
        call_to_action="Would you be open to a brief call this week?",
    )


def generate_outreach(company: dict, research: ResearchAgentOutput, qualification: QualificationAgentOutput) -> PersonalizationAgentOutput:
    if not claude_service.is_configured:
        return _fallback_personalization(company, research)

    user_prompt = (
        f"Company name: {company.get('company_name')}\n"
        f"Contact role (if known): {company.get('contact_role')}\n"
        f"Research JSON: {research.model_dump_json()}\n"
        f"Qualification reason: {qualification.reason}\n"
        f"Matching factors: {qualification.matching_factors}\n"
    )

    try:
        data = claude_service.complete_json(SYSTEM_PROMPT, user_prompt, max_tokens=600)
        if not data:
            return _fallback_personalization(company, research)
        return PersonalizationAgentOutput.model_validate(data)
    except ClaudeUnavailableError as exc:
        logger.warning("Personalization agent falling back: %s", exc)
        return _fallback_personalization(company, research)
    except Exception as exc:
        logger.warning("Personalization agent got invalid data: %s", exc)
        return _fallback_personalization(company, research)
