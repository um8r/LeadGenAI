"""Orchestrates the full lead generation pipeline for one campaign:

discovery -> research -> qualification/scoring -> personalization -> save

One company failing at any stage never aborts the whole run - it's logged
and the pipeline continues with the next company.
"""
from __future__ import annotations

import json
import logging

from sqlalchemy.orm import Session

from backend import crud, models
from backend.config import get_settings
from backend.services.lead_researcher import research_company
from backend.services.lead_scorer import compute_score_breakdown, qualify_lead
from backend.services.lead_sources import get_lead_source
from backend.services.personalization import generate_outreach

logger = logging.getLogger("leadgenai")


def run_pipeline_for_campaign(db: Session, campaign: models.Campaign, limit: int = 15) -> list[models.Lead]:
    settings = get_settings()
    source = get_lead_source(settings.demo_mode)

    campaign_dict = {
        "target_industry": campaign.target_industry,
        "target_location": campaign.target_location,
        "ideal_customer_description": campaign.ideal_customer_description,
        "target_role": campaign.target_role,
        "min_company_size": campaign.min_company_size,
        "max_company_size": campaign.max_company_size,
    }

    companies = source.find_companies(
        industry=campaign.target_industry,
        location=campaign.target_location,
        keywords=campaign.target_keywords,
        limit=limit,
    )

    created_leads: list[models.Lead] = []

    for company in companies:
        try:
            research, scrape = research_company(company)
            qualification = qualify_lead(company, campaign_dict, research)
            breakdown = compute_score_breakdown(company, research, campaign_dict)
            outreach = generate_outreach(company, research, qualification)

            lead_data = {
                "company_name": company.get("company_name", "Unknown"),
                "website": company.get("website", ""),
                "industry": research.industry or company.get("industry", ""),
                "location": company.get("location", ""),
                "company_description": research.company_summary,
                "contact_name": company.get("contact_name", "Unknown"),
                "contact_role": company.get("contact_role", "Unknown"),
                "contact_email": "",
                "company_size": company.get("company_size", ""),
                "source": "demo" if settings.demo_mode else "external",
                "lead_score": qualification.score,
                "score_breakdown": json.dumps(breakdown),
                "lead_status": qualification.classification,
                "qualification_reason": qualification.reason,
                "matching_factors": json.dumps(qualification.matching_factors),
                "negative_factors": json.dumps(qualification.negative_factors),
                "pain_points": json.dumps(research.possible_pain_points),
                "ai_summary": research.company_summary,
                "personalized_subject": outreach.subject,
                "personalized_message": (
                    f"{outreach.opening}\n\n{outreach.message}\n\n"
                    f"{outreach.value_proposition}\n\n{outreach.call_to_action}"
                ),
                "outreach_json": outreach.model_dump_json(),
                "outreach_status": "Pending Review",
            }

            db_lead = crud.create_lead(db, campaign.id, lead_data, is_demo=settings.demo_mode)

            crud.create_research(db, db_lead.id, {
                "research_text": research.company_summary,
                "technologies": json.dumps(research.technologies),
                "services": json.dumps(research.products_services),
                "source_urls": json.dumps(scrape.get("urls_used", [])),
            })

            created_leads.append(db_lead)
        except Exception as exc:  # noqa: BLE001 - one bad company must not kill the run
            logger.error("Pipeline failed for company %s: %s", company.get("company_name"), exc)
            continue

    return created_leads
