from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db import get_db
from app.models.user import User
from app.schemas.insights import InsightsOut
from app.services.insights_service import compute_insights

router = APIRouter()


@router.get("/insights", response_model=InsightsOut)
def get_insights(
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
) -> InsightsOut:
    return compute_insights(db, current.id)
