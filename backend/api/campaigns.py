"""Campaign endpoints, including triggering the lead-generation pipeline."""
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend import crud, schemas
from backend.database import get_db
from backend.services.pipeline import run_pipeline_for_campaign

logger = logging.getLogger("leadgenai")
router = APIRouter(prefix="/api/campaigns", tags=["campaigns"])


@router.post("", response_model=schemas.CampaignOut)
def create_campaign(campaign: schemas.CampaignCreate, db: Session = Depends(get_db)):
    return crud.create_campaign(db, campaign)


@router.get("", response_model=list[schemas.CampaignOut])
def list_campaigns(db: Session = Depends(get_db)):
    return crud.get_campaigns(db)


@router.get("/{campaign_id}", response_model=schemas.CampaignOut)
def get_campaign(campaign_id: int, db: Session = Depends(get_db)):
    campaign = crud.get_campaign(db, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found.")
    return campaign


@router.post("/{campaign_id}/generate", response_model=list[schemas.LeadOut])
def generate_leads(campaign_id: int, limit: int = 15, db: Session = Depends(get_db)):
    campaign = crud.get_campaign(db, campaign_id)
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found.")
    try:
        leads = run_pipeline_for_campaign(db, campaign, limit=limit)
    except Exception as exc:
        logger.error("Lead generation failed for campaign %s: %s", campaign_id, exc)
        raise HTTPException(status_code=500, detail="Lead generation failed. See server logs.") from exc
    return leads
