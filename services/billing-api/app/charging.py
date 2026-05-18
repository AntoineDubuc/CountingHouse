from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.events import publish_invoice_event
from app.models import DunningState, Invoice, Payment, PaymentMethod
from app.payrail_client import PayRailError, PayRailV1Client


class NoPaymentMethod(Exception):
    pass


def default_payment_method(session: Session, customer_id: int) -> Optional[PaymentMethod]:
    return session.scalar(
        select(PaymentMethod)
        .where(PaymentMethod.customer_id == customer_id, PaymentMethod.is_default.is_(True))
        .order_by(PaymentMethod.id.desc())
    )


def mark_paid(invoice: Invoice, payment: Payment) -> None:
    invoice.status = "paid"
    invoice.paid_at = datetime.utcnow()
    publish_invoice_event("invoice.paid", invoice, payment)


def charge_invoice(session: Session, invoice: Invoice, payrail: PayRailV1Client, source: str = "portal") -> Payment:
    if invoice.status != "open":
        raise ValueError(f"invoice {invoice.number} is {invoice.status}, not open")
    if invoice.total_cents == 0:
        payment = Payment(invoice_id=invoice.id, amount_cents=0, currency=invoice.currency, status="succeeded", source=source)
        session.add(payment)
        mark_paid(invoice, payment)
        return payment

    method = default_payment_method(session, invoice.customer_id)
    if method is None:
        raise NoPaymentMethod(f"customer {invoice.customer_id} has no payment method")

    attempt = len(invoice.payments) + 1
