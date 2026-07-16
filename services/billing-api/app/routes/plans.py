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


@router.post("", response_model=PlanOut, status_code=201)
def create_plan(body: PlanIn, session: Session = Depends(get_session)):
    if session.scalar(select(Plan).where(Plan.code == body.code)):
        raise HTTPException(409, "plan code already exists")
    plan = Plan(**body.model_dump())
    session.add(plan)
    session.commit()
    return plan


@router.post("/{code}/archive", response_model=PlanOut)
def archive_plan(code: str, session: Session = Depends(get_session)):
    plan = session.scalar(select(Plan).where(Plan.code == code))
    if plan is None:
        raise HTTPException(404, "plan not found")
    plan.active = False
    session.commit()
    return plan
