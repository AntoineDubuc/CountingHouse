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
    try:
        charge = payrail.create_charge(
            token=method.payrail_v1_token,
            amount_cents=invoice.total_cents,
            currency=invoice.currency,
            idempotency_key=f"inv-{invoice.id}-attempt-{attempt}",
            description=f"Invoice {invoice.number}",
        )
    except PayRailError as exc:
        payment = Payment(
            invoice_id=invoice.id,
            amount_cents=invoice.total_cents,
            currency=invoice.currency,
            status="failed",
            attempt_number=attempt,
            failure_code=exc.code or "processor_error",
            source=source,
        )
        session.add(payment)
        _start_dunning(session, invoice)
        return payment

    payment = Payment(
        invoice_id=invoice.id,
        amount_cents=invoice.total_cents,
        currency=invoice.currency,
        status="succeeded" if charge.status == "succeeded" else "failed",
        attempt_number=attempt,
        payrail_v1_charge_id=charge.id or None,
        payrail_v1_status=charge.status,
        failure_code=charge.failure_code,
        source=source,
    )
    session.add(payment)
    if payment.status == "succeeded":
        mark_paid(invoice, payment)
    else:
        _start_dunning(session, invoice)
        publish_invoice_event("invoice.payment_failed", invoice, payment)
    return payment


def _start_dunning(session: Session, invoice: Invoice) -> None:
    existing = session.scalar(select(DunningState).where(DunningState.invoice_id == invoice.id))
    if existing is None:
        session.add(DunningState(invoice_id=invoice.id, attempts=1, last_attempt_at=datetime.utcnow()))


def refund_payment(session: Session, payment: Payment, amount_cents: int, payrail: PayRailV1Client) -> Payment:
    if payment.status != "succeeded" or not payment.payrail_v1_charge_id:
        raise ValueError("only succeeded PayRail payments can be refunded")
    remaining = payment.amount_cents - payment.refunded_cents
    if amount_cents > remaining:
        raise ValueError(f"refund exceeds remaining {remaining}")
    payrail.refund(payment.payrail_v1_charge_id, amount_cents)
    payment.refunded_cents += amount_cents
    if payment.refunded_cents == payment.amount_cents:
        payment.status = "refunded"
    return payment
