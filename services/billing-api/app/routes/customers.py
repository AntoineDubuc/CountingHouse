from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Customer, Invoice, PaymentMethod, Subscription
from app.payrail_client import PayRailError, PayRailV1Client, get_payrail
from app.schemas import CardIn, CustomerIn, CustomerOut, CustomerSubscriptionOut, InvoiceOut, PaymentMethodOut

router = APIRouter(prefix="/customers", tags=["customers"])


def _get_customer(session: Session, customer_id: int) -> Customer:
    customer = session.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(404, "customer not found")
    return customer


@router.post("", response_model=CustomerOut, status_code=201)
def create_customer(body: CustomerIn, session: Session = Depends(get_session)):
    customer = Customer(**body.model_dump())
    session.add(customer)
    session.commit()
    return customer


@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(customer_id: int, session: Session = Depends(get_session)):
    return _get_customer(session, customer_id)


@router.get("/{customer_id}/invoices", response_model=list[InvoiceOut])
def list_invoices(customer_id: int, status: str | None = None, session: Session = Depends(get_session)):
    _get_customer(session, customer_id)
    query = select(Invoice).where(Invoice.customer_id == customer_id)
    if status:
        query = query.where(Invoice.status == status)
    return session.scalars(query.order_by(Invoice.period_start.desc())).all()


@router.get("/{customer_id}/subscriptions", response_model=list[CustomerSubscriptionOut])
def list_subscriptions(customer_id: int, session: Session = Depends(get_session)):
    _get_customer(session, customer_id)
    query = select(Subscription).where(Subscription.customer_id == customer_id)
    return session.scalars(query.order_by(Subscription.id.desc())).all()


@router.get("/{customer_id}/payment-method", response_model=PaymentMethodOut)
def get_payment_method(customer_id: int, session: Session = Depends(get_session)):
    method = session.scalar(
        select(PaymentMethod)
        .where(PaymentMethod.customer_id == customer_id, PaymentMethod.is_default.is_(True))
        .order_by(PaymentMethod.id.desc())
    )
    if method is None:
        raise HTTPException(404, "no payment method on file")
    return method


@router.put("/{customer_id}/payment-method", response_model=PaymentMethodOut)
def set_payment_method(
    customer_id: int,
    card: CardIn,
    session: Session = Depends(get_session),
    payrail: PayRailV1Client = Depends(get_payrail),
):
    _get_customer(session, customer_id)
    try:
        token = payrail.create_token(card.card_number, card.exp_month, card.exp_year, card.cvc)
    except PayRailError as exc:
        raise HTTPException(402, f"card rejected: {exc.code or exc}")
    for existing in session.scalars(select(PaymentMethod).where(PaymentMethod.customer_id == customer_id)):
        existing.is_default = False
    method = PaymentMethod(
        customer_id=customer_id,
        payrail_v1_token=token.id,
        brand=token.brand,
        last4=token.last4,
        exp_month=token.exp_month,
        exp_year=token.exp_year,
        is_default=True,
    )
    session.add(method)
    session.commit()
    return method
