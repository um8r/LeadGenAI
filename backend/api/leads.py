"""Lead endpoints: list/filter, detail, update, delete, approval, CSV export."""
import csv
import io
import json
import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from backend import crud, schemas
from backend.database import get_db

logger = logging.getLogger("leadgenai")
router = APIRouter(prefix="/api/leads", tags=["leads"])

VALID_APPROVAL_DECISIONS = {"Approved", "Rejected"}
EXPORT_COLUMNS = [
    "Company", "Website", "Industry", "Location", "Contact", "Role",
    "Lead Score", "Status", "Reason", "Pain Points", "AI Message", "Created At",
]


def _lead_to_row(lead) -> list:
    pain_points = json.loads(lead.pain_points or "[]")
    return [
        lead.company_name, lead.website, lead.industry, lead.location,
        lead.contact_name, lead.contact_role, lead.lead_score, lead.lead_status,
        lead.qualification_reason, "; ".join(pain_points), lead.personalized_message,
        lead.created_at.isoformat() if lead.created_at else "",
    ]


@router.get("", response_model=list[schemas.LeadOut])
def list_leads(
    status: str | None = None,
    industry: str | None = None,
    location: str | None = None,
    campaign_id: int | None = None,
    min_score: int | None = None,
    db: Session = Depends(get_db),
):
    return crud.get_leads(db, status=status, industry=industry, location=location,
                           campaign_id=campaign_id, min_score=min_score)


@router.get("/export")
def export_leads(scope: str = "all", db: Session = Depends(get_db)):
    """scope: all | qualified | hot"""
    status_filter = None
    if scope == "hot":
        status_filter = "Hot"
    elif scope == "qualified":
        status_filter = "Qualified"

    if scope == "qualified":
        leads = [l for l in crud.get_leads(db) if l.lead_status in ("Hot", "Qualified")]
    else:
        leads = crud.get_leads(db, status=status_filter)

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(EXPORT_COLUMNS)
    for lead in leads:
        writer.writerow(_lead_to_row(lead))
    buffer.seek(0)

    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=leads_{scope}.csv"},
    )


@router.get("/{lead_id}", response_model=schemas.LeadOut)
def get_lead(lead_id: int, db: Session = Depends(get_db)):
    lead = crud.get_lead(db, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")
    return lead


@router.put("/{lead_id}", response_model=schemas.LeadOut)
def update_lead(lead_id: int, updates: schemas.LeadUpdate, db: Session = Depends(get_db)):
    lead = crud.update_lead(db, lead_id, updates)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")
    return lead


@router.delete("/{lead_id}")
def delete_lead(lead_id: int, db: Session = Depends(get_db)):
    ok = crud.delete_lead(db, lead_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Lead not found.")
    return {"deleted": True}


@router.post("/{lead_id}/approve-outreach", response_model=schemas.LeadOut)
def approve_outreach(lead_id: int, decision: str, db: Session = Depends(get_db)):
    """Human-in-the-loop approval step. decision must be 'Approved' or
    'Rejected'. This endpoint never sends anything - actual sending stays
    disabled unless a real email provider is explicitly configured."""
    if decision not in VALID_APPROVAL_DECISIONS:
        raise HTTPException(status_code=400, detail="decision must be 'Approved' or 'Rejected'.")
    lead = crud.approve_outreach(db, lead_id, decision)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")
    return lead
