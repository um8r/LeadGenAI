"""Agent 2 - Lead Qualification + transparent scoring system.

The numeric score is ALWAYS computed by the deterministic rule-based
framework below (never a raw number invented by the model), so scores are
reproducible and explainable. Claude (when configured) is used only to
write the natural-language reasoning and to flag matching/negative
factors grounded in the research output - not to pick the number.

Point breakdown (matches spec section 8):
  Industry match           0-25
  Location match           0-15
  Company size fit         0-15
  Business need (pain pts) 0-20
  Tech/business signals    0-10
  Decision-maker relevance 0-15
  ------------------------------
  Total                    100
"""
from __future__ import annotations

import logging
import re

from backend.schemas import QualificationAgentOutput, ResearchAgentOutput
from backend.services.claude_service import claude_service, ClaudeUnavailableError

logger = logging.getLogger("leadgenai")


def classify(score: int) -> str:
    if score >= 90:
        return "Hot"
    if score >= 75:
        return "Qualified"
    if score >= 50:
        return "Potential"
    return "Low Priority"


def _size_bucket_to_range(bucket: str) -> tuple[int, int]:
    match = re.findall(r"\d+", bucket or "")
    if len(match) >= 2:
        return int(match[0]), int(match[1])
    if len(match) == 1:
        return int(match[0]), int(match[0])
    return 0, 0


def score_industry(company_industry: str, target_industry: str) -> int:
    if not target_industry:
        return 15  # neutral-positive when user gave no constraint
    if not company_industry:
        return 5
    if company_industry.strip().lower() == target_industry.strip().lower():
        return 25
    if target_industry.strip().lower() in company_industry.strip().lower():
        return 18
    return 5


def score_location(company_location: str, target_location: str) -> int:
    if not target_location:
        return 10
    if not company_location:
        return 3
    if target_location.strip().lower() in company_location.strip().lower():
        return 15
    # crude same-state check e.g. "Austin, TX" vs "TX"
    target_parts = {p.strip().lower() for p in target_location.split(",")}
    company_parts = {p.strip().lower() for p in company_location.split(",")}
    if target_parts & company_parts:
        return 8
    return 2


def score_company_size(company_size: str, min_size: int, max_size: int) -> int:
    if not min_size and not max_size:
        return 10
    lo, hi = _size_bucket_to_range(company_size)
    if lo == 0 and hi == 0:
        return 5
    if max_size and (lo > max_size):
        return 2
    if min_size and (hi < min_size):
        return 2
    return 15


def score_business_need(pain_points: list[str]) -> int:
    if not pain_points:
        return 5
    count = len(pain_points)
    return min(20, 8 + count * 4)


def score_tech_signals(technologies: list[str], business_signals: list[str]) -> int:
    total = len(technologies) + len(business_signals)
    return min(10, total * 2)


def score_decision_maker(contact_role: str, target_role: str) -> int:
    if not target_role:
        return 8
    if not contact_role or contact_role.lower() == "unknown":
        return 3
    if target_role.strip().lower() in contact_role.strip().lower():
        return 15
    return 6


def compute_score_breakdown(company: dict, research: ResearchAgentOutput, campaign: dict) -> dict:
    breakdown = {
        "industry_match": score_industry(research.industry or company.get("industry", ""), campaign.get("target_industry", "")),
        "location_match": score_location(company.get("location", ""), campaign.get("target_location", "")),
        "company_size": score_company_size(company.get("company_size", ""), campaign.get("min_company_size", 0), campaign.get("max_company_size", 0)),
        "business_need": score_business_need(research.possible_pain_points),
        "tech_signals": score_tech_signals(research.technologies, research.business_signals),
        "decision_maker": score_decision_maker(company.get("contact_role", ""), campaign.get("target_role", "")),
    }
    breakdown["total"] = sum(breakdown.values())
    return breakdown


SYSTEM_PROMPT = """You are a B2B lead qualification analyst. You are given the \
ideal customer profile a business is targeting, and structured research \
about one specific company, plus an ALREADY-COMPUTED numeric score and \
classification (do not change or recompute these numbers - your job is \
only to explain them and list supporting/opposing factors).

Respond with ONLY a JSON object matching exactly this schema, no prose, no \
markdown fences:
{
  "qualified": boolean,
  "score": integer,
  "classification": string,
  "reason": string,
  "matching_factors": [string],
  "negative_factors": [string]
}
Use the exact score and classification you were given. "qualified" should \
be true if classification is "Hot" or "Qualified". Base matching_factors \
and negative_factors ONLY on the research data provided - do not invent \
facts about the company."""


def _fallback_qualification(score: int, classification: str, research: ResearchAgentOutput, breakdown: dict) -> QualificationAgentOutput:
    matching = []
    if breakdown["industry_match"] >= 18:
        matching.append("Industry closely matches the target profile.")
    if breakdown["location_match"] >= 8:
        matching.append("Location matches or overlaps the target area.")
    if research.possible_pain_points:
        matching.append("Research surfaced potential pain points the product could address.")
    negative = []
    if breakdown["industry_match"] < 10:
        negative.append("Industry does not clearly match the target profile.")
    if breakdown["decision_maker"] < 6:
        negative.append("No confirmed decision-maker contact matching the target role.")
    if not research.relevant_facts and not research.possible_pain_points:
        negative.append("Limited public information available for this company.")

    return QualificationAgentOutput(
        qualified=classification in ("Hot", "Qualified"),
        score=score,
        classification=classification,
        reason=(
            f"Score of {score}/100 computed from industry, location, company size, "
            f"business-need signals, technology signals, and decision-maker fit "
            f"(rule-based scoring; AI reasoning unavailable - no Claude API key configured)."
        ),
        matching_factors=matching or ["No strong matching factors identified."],
        negative_factors=negative or ["No significant negative factors identified."],
    )


def qualify_lead(company: dict, campaign: dict, research: ResearchAgentOutput) -> QualificationAgentOutput:
    breakdown = compute_score_breakdown(company, research, campaign)
    score = breakdown["total"]
    classification = classify(score)

    if not claude_service.is_configured:
        return _fallback_qualification(score, classification, research, breakdown)

    user_prompt = (
        f"Ideal customer profile: {campaign.get('ideal_customer_description')}\n"
        f"Target industry: {campaign.get('target_industry')}\n"
        f"Target location: {campaign.get('target_location')}\n"
        f"Target decision-maker role: {campaign.get('target_role')}\n"
        f"Target company size range: {campaign.get('min_company_size')}-{campaign.get('max_company_size')}\n\n"
        f"Company research JSON: {research.model_dump_json()}\n"
        f"Company contact role: {company.get('contact_role')}\n\n"
        f"Computed score: {score}\n"
        f"Computed classification: {classification}\n"
        f"Score breakdown: {breakdown}\n"
    )

    try:
        data = claude_service.complete_json(SYSTEM_PROMPT, user_prompt, max_tokens=500)
        if not data:
            return _fallback_qualification(score, classification, research, breakdown)
        data["score"] = score
        data["classification"] = classification
        return QualificationAgentOutput.model_validate(data)
    except ClaudeUnavailableError as exc:
        logger.warning("Qualification agent falling back: %s", exc)
        return _fallback_qualification(score, classification, research, breakdown)
    except Exception as exc:
        logger.warning("Qualification agent got invalid data: %s", exc)
        return _fallback_qualification(score, classification, research, breakdown)
