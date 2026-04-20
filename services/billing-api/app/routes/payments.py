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


@router.post("/{payment_id}/refund", response_model=PaymentOut)
def refund(
    payment_id: int,
    body: RefundIn,
    session: Session = Depends(get_session),
    payrail: PayRailV1Client = Depends(get_payrail),
):
    payment = session.get(Payment, payment_id)
    if payment is None:
        raise HTTPException(404, "payment not found")
    amount = body.amount_cents or (payment.amount_cents - payment.refunded_cents)
    try:
        refund_payment(session, payment, amount, payrail)
    except ValueError as exc:
        raise HTTPException(409, str(exc))
    except PayRailError as exc:
        raise HTTPException(502, f"refund failed at PayRail: {exc}")
    session.commit()
    return payment
