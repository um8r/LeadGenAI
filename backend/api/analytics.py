"""Analytics endpoint."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend import crud, schemas
from backend.database import get_db

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("", response_model=schemas.AnalyticsOut)
def get_analytics(db: Session = Depends(get_db)):
    return crud.get_analytics(db)
