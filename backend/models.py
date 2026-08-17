"""SQLAlchemy ORM models for LeadGenAI."""
import datetime as dt

from sqlalchemy import (
    Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey
)
from sqlalchemy.orm import relationship

from backend.database import Base


def utcnow() -> dt.datetime:
    return dt.datetime.utcnow()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=utcnow)

    campaigns = relationship("Campaign", back_populates="user", cascade="all, delete-orphan")


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    name = Column(String(255), nullable=False)
    target_industry = Column(String(255), default="")
    target_location = Column(String(255), default="")
    target_keywords = Column(String(500), default="")
    ideal_customer_description = Column(Text, default="")
    target_role = Column(String(255), default="")
    min_company_size = Column(Integer, default=0)
    max_company_size = Column(Integer, default=0)
    is_demo = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="campaigns")
    leads = relationship("Lead", back_populates="campaign", cascade="all, delete-orphan")


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=False)

    company_name = Column(String(255), nullable=False)
    website = Column(String(500), default="")
    industry = Column(String(255), default="")
    location = Column(String(255), default="")
    company_description = Column(Text, default="")
    contact_name = Column(String(255), default="")
    contact_role = Column(String(255), default="")
    contact_email = Column(String(255), default="")
    company_size = Column(String(100), default="")
    source = Column(String(100), default="demo")
    is_demo = Column(Boolean, default=False)

    lead_score = Column(Integer, default=0)
    score_breakdown = Column(Text, default="{}")  # JSON string
    lead_status = Column(String(50), default="Low Priority")
    qualification_reason = Column(Text, default="")
    matching_factors = Column(Text, default="[]")   # JSON list
    negative_factors = Column(Text, default="[]")   # JSON list
    pain_points = Column(Text, default="[]")         # JSON list
    ai_summary = Column(Text, default="")

    personalized_subject = Column(String(500), default="")
    personalized_message = Column(Text, default="")
    outreach_json = Column(Text, default="{}")       # full personalization JSON
    outreach_status = Column(String(50), default="Pending Review")  # Pending Review/Approved/Rejected/Contacted

    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    campaign = relationship("Campaign", back_populates="leads")
    research = relationship("Research", back_populates="lead", uselist=False, cascade="all, delete-orphan")


class Research(Base):
    __tablename__ = "research"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=False)
    research_text = Column(Text, default="")
    technologies = Column(Text, default="[]")   # JSON list
    services = Column(Text, default="[]")       # JSON list
    source_urls = Column(Text, default="[]")    # JSON list
    created_at = Column(DateTime, default=utcnow)

    lead = relationship("Lead", back_populates="research")
