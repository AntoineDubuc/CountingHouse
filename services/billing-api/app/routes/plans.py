from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Plan
from app.schemas import PlanIn, PlanOut

router = APIRouter(prefix="/plans", tags=["plans"])


@router.get("", response_model=list[PlanOut])
def list_plans(include_inactive: bool = False, session: Session = Depends(get_session)):
    query = select(Plan)
    if not include_inactive:
        query = query.where(Plan.active.is_(True))
    return session.scalars(query.order_by(Plan.unit_amount_cents)).all()


