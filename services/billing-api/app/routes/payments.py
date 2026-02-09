from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.charging import refund_payment
from app.db import get_session
from app.models import Payment
from app.payrail_client import PayRailError, PayRailV1Client, get_payrail
from app.schemas import PaymentOut, RefundIn

router = APIRouter(prefix="/payments", tags=["payments"])


@router.get("/{payment_id}", response_model=PaymentOut)
def get_payment(payment_id: int, session: Session = Depends(get_session)):
    payment = session.get(Payment, payment_id)
    if payment is None:
        raise HTTPException(404, "payment not found")
    return payment


