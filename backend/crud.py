"""Database access functions. Keeps SQLAlchemy queries out of the API layer."""
import json
from typing import Optional

from sqlalchemy.orm import Session

from backend import models, schemas
from backend.auth import hash_password


# ---------- Users ----------

def create_user(db: Session, user: schemas.UserCreate) -> models.User:
    db_user = models.User(
        name=user.name,
        email=user.email,
        password_hash=hash_password(user.password),
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def get_user_by_email(db: Session, email: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.email == email).first()


# ---------- Campaigns ----------

def create_campaign(db: Session, campaign: schemas.CampaignCreate, is_demo: bool = False) -> models.Campaign:
    db_campaign = models.Campaign(**campaign.model_dump(), is_demo=is_demo)
    db.add(db_campaign)
    db.commit()
    db.refresh(db_campaign)
    return db_campaign


def get_campaigns(db: Session, skip: int = 0, limit: int = 200):
    return db.query(models.Campaign).order_by(models.Campaign.created_at.desc()).offset(skip).limit(limit).all()


def get_campaign(db: Session, campaign_id: int) -> Optional[models.Campaign]:
    return db.query(models.Campaign).filter(models.Campaign.id == campaign_id).first()


# ---------- Leads ----------

def create_lead(db: Session, campaign_id: int, lead_data: dict, is_demo: bool = False) -> models.Lead:
    db_lead = models.Lead(campaign_id=campaign_id, is_demo=is_demo, **lead_data)
    db.add(db_lead)
    db.commit()
    db.refresh(db_lead)
    return db_lead


def get_leads(
    db: Session,
    status: Optional[str] = None,
    industry: Optional[str] = None,
    location: Optional[str] = None,
    campaign_id: Optional[int] = None,
    min_score: Optional[int] = None,
    skip: int = 0,
    limit: int = 500,
):
    query = db.query(models.Lead)
    if status:
        query = query.filter(models.Lead.lead_status == status)
    if industry:
        query = query.filter(models.Lead.industry.ilike(f"%{industry}%"))
    if location:
        query = query.filter(models.Lead.location.ilike(f"%{location}%"))
    if campaign_id:
        query = query.filter(models.Lead.campaign_id == campaign_id)
    if min_score is not None:
        query = query.filter(models.Lead.lead_score >= min_score)
    return query.order_by(models.Lead.lead_score.desc()).offset(skip).limit(limit).all()


def get_lead(db: Session, lead_id: int) -> Optional[models.Lead]:
    return db.query(models.Lead).filter(models.Lead.id == lead_id).first()


def update_lead(db: Session, lead_id: int, updates: schemas.LeadUpdate) -> Optional[models.Lead]:
    db_lead = get_lead(db, lead_id)
    if not db_lead:
        return None
    for field, value in updates.model_dump(exclude_unset=True).items():
        setattr(db_lead, field, value)
    db.commit()
    db.refresh(db_lead)
    return db_lead


def delete_lead(db: Session, lead_id: int) -> bool:
    db_lead = get_lead(db, lead_id)
    if not db_lead:
        return False
    db.delete(db_lead)
    db.commit()
    return True


def approve_outreach(db: Session, lead_id: int, decision: str) -> Optional[models.Lead]:
    """decision: 'Approved' | 'Rejected'. Sending itself stays out of scope
    unless a real email provider is configured (see config.email_provider_enabled)."""
    db_lead = get_lead(db, lead_id)
    if not db_lead:
        return None
    db_lead.outreach_status = decision
    db.commit()
    db.refresh(db_lead)
    return db_lead


def create_research(db: Session, lead_id: int, research_data: dict) -> models.Research:
    db_research = models.Research(lead_id=lead_id, **research_data)
    db.add(db_research)
    db.commit()
    db.refresh(db_research)
    return db_research


# ---------- Analytics ----------

def get_analytics(db: Session) -> dict:
    leads = db.query(models.Lead).all()
    total = len(leads)
    hot = sum(1 for l in leads if l.lead_status == "Hot")
    qualified = sum(1 for l in leads if l.lead_status == "Qualified")
    potential = sum(1 for l in leads if l.lead_status == "Potential")
    low = sum(1 for l in leads if l.lead_status == "Low Priority")
    avg_score = round(sum(l.lead_score for l in leads) / total, 1) if total else 0.0
    qual_rate = round(((hot + qualified) / total) * 100, 1) if total else 0.0

    by_industry, by_location, by_campaign, by_day = {}, {}, {}, {}
    for l in leads:
        by_industry[l.industry or "Unknown"] = by_industry.get(l.industry or "Unknown", 0) + 1
        by_location[l.location or "Unknown"] = by_location.get(l.location or "Unknown", 0) + 1
        campaign_name = l.campaign.name if l.campaign else "Unknown"
        by_campaign[campaign_name] = by_campaign.get(campaign_name, 0) + 1
        day = l.created_at.strftime("%Y-%m-%d") if l.created_at else "unknown"
        by_day[day] = by_day.get(day, 0) + 1

    return {
        "total_leads": total,
        "hot_leads": hot,
        "qualified_leads": qualified,
        "potential_leads": potential,
        "low_priority_leads": low,
        "average_score": avg_score,
        "qualification_rate": qual_rate,
        "leads_by_industry": by_industry,
        "leads_by_location": by_location,
        "leads_by_campaign": by_campaign,
        "leads_by_day": by_day,
    }
