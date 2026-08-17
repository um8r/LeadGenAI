"""Pydantic schemas: request/response validation and Claude output validation."""
from __future__ import annotations

import datetime as dt
from typing import List, Optional

from pydantic import BaseModel, Field


# ---------- Users / Auth ----------

class UserCreate(BaseModel):
    name: str
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    created_at: dt.datetime

    class Config:
        from_attributes = True


# ---------- Campaigns ----------

class CampaignCreate(BaseModel):
    name: str
    target_industry: str = ""
    target_location: str = ""
    target_keywords: str = ""
    ideal_customer_description: str = ""
    target_role: str = ""
    min_company_size: int = 0
    max_company_size: int = 0
    user_id: Optional[int] = None


class CampaignOut(BaseModel):
    id: int
    name: str
    target_industry: str
    target_location: str
    target_keywords: str
    ideal_customer_description: str
    target_role: str
    min_company_size: int
    max_company_size: int
    is_demo: bool
    created_at: dt.datetime

    class Config:
        from_attributes = True


# ---------- Leads ----------

class LeadUpdate(BaseModel):
    contact_name: Optional[str] = None
    contact_role: Optional[str] = None
    contact_email: Optional[str] = None
    lead_status: Optional[str] = None
    personalized_subject: Optional[str] = None
    personalized_message: Optional[str] = None
    outreach_status: Optional[str] = None


class LeadOut(BaseModel):
    id: int
    campaign_id: int
    company_name: str
    website: str
    industry: str
    location: str
    company_description: str
    contact_name: str
    contact_role: str
    contact_email: str
    company_size: str
    source: str
    is_demo: bool
    lead_score: int
    score_breakdown: str
    lead_status: str
    qualification_reason: str
    matching_factors: str
    negative_factors: str
    pain_points: str
    ai_summary: str
    personalized_subject: str
    personalized_message: str
    outreach_status: str
    created_at: dt.datetime
    updated_at: dt.datetime

    class Config:
        from_attributes = True


# ---------- AI agent output contracts (used to validate Claude's JSON) ----------

class ResearchAgentOutput(BaseModel):
    company_summary: str = ""
    industry: str = ""
    products_services: List[str] = Field(default_factory=list)
    possible_pain_points: List[str] = Field(default_factory=list)
    technologies: List[str] = Field(default_factory=list)
    business_signals: List[str] = Field(default_factory=list)
    relevant_facts: List[str] = Field(default_factory=list)


class QualificationAgentOutput(BaseModel):
    qualified: bool = False
    score: int = 0
    classification: str = "Low Priority"
    reason: str = ""
    matching_factors: List[str] = Field(default_factory=list)
    negative_factors: List[str] = Field(default_factory=list)


class PersonalizationAgentOutput(BaseModel):
    subject: str = ""
    opening: str = ""
    message: str = ""
    value_proposition: str = ""
    call_to_action: str = ""


# ---------- Analytics ----------

class AnalyticsOut(BaseModel):
    total_leads: int
    hot_leads: int
    qualified_leads: int
    potential_leads: int
    low_priority_leads: int
    average_score: float
    qualification_rate: float
    leads_by_industry: dict
    leads_by_location: dict
    leads_by_campaign: dict
    leads_by_day: dict
