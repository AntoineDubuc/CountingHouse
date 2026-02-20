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


