from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Customer, Invoice, PaymentMethod
from app.payrail_client import PayRailError, PayRailV1Client, get_payrail
from app.schemas import CardIn, CustomerIn, CustomerOut, InvoiceOut, PaymentMethodOut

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


