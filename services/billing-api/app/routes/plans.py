from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Plan
from app.schemas import PlanIn, PlanOut

router = APIRouter(prefix="/plans", tags=["plans"])


