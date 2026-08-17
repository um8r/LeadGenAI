"""Agent 1 - Lead Research Agent.

Takes raw company info + scraped website text and produces a structured
summary. Uses Claude when configured; otherwise falls back to a clearly
labeled, non-hallucinated heuristic summary built only from what was
actually scraped.
"""
from __future__ import annotations

import logging

from backend.schemas import ResearchAgentOutput
from backend.services.claude_service import claude_service, ClaudeUnavailableError
from backend.services.scraper import fetch_company_website

logger = logging.getLogger("leadgenai")

SYSTEM_PROMPT = """You are a B2B research analyst. You will be given a company's \
name, industry, location, and (if available) text scraped from its website.

Your job is to summarize ONLY what can be reasonably inferred from the \
provided text. Do NOT invent facts, employee names, revenue figures, or \
technologies that are not evidenced by the input. If the website text is \
missing or uninformative, say so explicitly rather than guessing.

Respond with ONLY a JSON object matching exactly this schema, no prose, no \
markdown fences:
{
  "company_summary": string,
  "industry": string,
  "products_services": [string],
  "possible_pain_points": [string],
  "technologies": [string],
  "business_signals": [string],
  "relevant_facts": [string]
}
Keep each string concise (under ~25 words). If unknown, use an empty list \
or a short "Unknown - insufficient public information" string."""


def _fallback_research(company: dict, scrape: dict) -> ResearchAgentOutput:
    """Rule-based fallback used when Claude is not configured or errors.
    Only ever states facts we actually have - never invents anything."""
    facts = []
    if scrape.get("success"):
        facts.append("Website content was retrieved but not AI-analyzed (no Claude API key configured).")
    else:
        facts.append(f"Website could not be analyzed: {scrape.get('error') or 'not available'}.")

    return ResearchAgentOutput(
        company_summary=f"{company.get('company_name', 'This company')} operates in the "
                        f"{company.get('industry', 'Unknown')} industry"
                        f"{' in ' + company['location'] if company.get('location') else ''}. "
                        f"Detailed AI analysis unavailable in fallback mode.",
        industry=company.get("industry", "Unknown"),
        products_services=[],
        possible_pain_points=[],
        technologies=[],
        business_signals=[],
        relevant_facts=facts,
    )


def research_company(company: dict) -> tuple[ResearchAgentOutput, dict]:
    """Runs the research agent for a single company dict.
    Returns (ResearchAgentOutput, scrape_result)."""
    scrape = fetch_company_website(company.get("website", ""))

    if not claude_service.is_configured:
        return _fallback_research(company, scrape), scrape

    user_prompt = (
        f"Company name: {company.get('company_name')}\n"
        f"Industry (as provided): {company.get('industry')}\n"
        f"Location: {company.get('location')}\n"
        f"Website scrape succeeded: {scrape.get('success')}\n"
        f"Website text (may be empty): {scrape.get('text', '')[:4000]}\n"
    )

    try:
        data = claude_service.complete_json(SYSTEM_PROMPT, user_prompt, max_tokens=700)
        if not data:
            return _fallback_research(company, scrape), scrape
        return ResearchAgentOutput.model_validate(data), scrape
    except ClaudeUnavailableError as exc:
        logger.warning("Research agent falling back for %s: %s", company.get("company_name"), exc)
        return _fallback_research(company, scrape), scrape
    except Exception as exc:  # malformed Claude output
        logger.warning("Research agent got invalid data for %s: %s", company.get("company_name"), exc)
        return _fallback_research(company, scrape), scrape
