"""Endpoints used by our own jobs (dunning-worker, billing run). Not exposed publicly."""
from datetime import date, datetime

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.charging import NoPaymentMethod, charge_invoice, default_payment_method, mark_paid
from app.config import settings
from app.db import get_session
from app.events import publish_invoice_event
from app.invoicing import invoice_subscription
from app.models import DunningState, Invoice, Payment, Subscription
from app.payrail_client import PayRailV1Client, get_payrail
from app.schemas import BillingRunIn, RetryResultIn


def require_internal(x_internal_token: str = Header(default="")) -> None:
    if x_internal_token != settings.internal_token:
        raise HTTPException(401, "internal endpoint")


router = APIRouter(prefix="/internal", tags=["internal"], dependencies=[Depends(require_internal)])


@router.post("/billing-run")
def billing_run(
    body: BillingRunIn,
    session: Session = Depends(get_session),
    payrail: PayRailV1Client = Depends(get_payrail),
):
    due = session.scalars(
        select(Subscription).where(
            Subscription.status.in_(("active", "trialing")),
            Subscription.current_period_end <= body.run_date,
        )
    ).all()
    created, charged, failed = 0, 0, 0
    for sub in due:
        invoice = invoice_subscription(session, sub)
        session.flush()
        invoice.status = "open"
        created += 1
        if body.charge:
            try:
                payment = charge_invoice(session, invoice, payrail, source="billing_run")
            except NoPaymentMethod:
                failed += 1
                continue
            if payment.status == "succeeded":
                charged += 1
            else:
                failed += 1
    session.commit()
    return {"invoices_created": created, "charged": charged, "failed": failed}


@router.get("/dunning/candidates")
def dunning_candidates(session: Session = Depends(get_session)):
    """Open invoices with a failed payment and an open dunning state.

    Includes the PayRail v1 payment token so dunning-worker can retry the
    charge itself.
    """
    rows = session.execute(
        select(Invoice, DunningState)
        .join(DunningState, DunningState.invoice_id == Invoice.id)
        .where(Invoice.status == "open", DunningState.closed.is_(False))
    ).all()
    out = []
    for invoice, state in rows:
        method = default_payment_method(session, invoice.customer_id)
        out.append(
            {
                "invoice_id": invoice.id,
                "invoice_number": invoice.number,
                "customer_id": invoice.customer_id,
                "customer_email": invoice.customer.email,
                "customer_name": invoice.customer.name,
                "amount_cents": invoice.total_cents,
                "currency": invoice.currency,
                "due_at": invoice.due_at.isoformat() if invoice.due_at else None,
                "attempts": state.attempts,
                "reminders_sent": state.reminders_sent,
                "last_attempt_at": state.last_attempt_at.isoformat() if state.last_attempt_at else None,
                "next_attempt_on": state.next_attempt_on.isoformat() if state.next_attempt_on else None,
                "payrail_v1_token": method.payrail_v1_token if method else None,
            }
        )
    return out


@router.post("/invoices/{invoice_id}/retry-result")
def record_retry_result(invoice_id: int, body: RetryResultIn, session: Session = Depends(get_session)):
    invoice = session.get(Invoice, invoice_id)
    state = session.scalar(select(DunningState).where(DunningState.invoice_id == invoice_id))
    if invoice is None or state is None:
        raise HTTPException(404, "no dunning state for invoice")
    state.attempts += 1
    state.last_attempt_at = datetime.utcnow()
    payment = Payment(
        invoice_id=invoice.id,
        amount_cents=invoice.total_cents,
        currency=invoice.currency,
        status=body.status,
        attempt_number=len(invoice.payments) + 1,
        payrail_v1_charge_id=body.payrail_v1_charge_id,
        payrail_v1_status=body.status,
        failure_code=body.failure_code,
        source="dunning",
    )
    session.add(payment)
    if body.status == "succeeded":
        state.closed = True
        mark_paid(invoice, payment)
    elif body.final_attempt:
        state.closed = True
        invoice.status = "uncollectible"
        publish_invoice_event("invoice.uncollectible", invoice, payment)
    session.commit()
    return {"invoice_status": invoice.status, "attempts": state.attempts}


@router.post("/invoices/{invoice_id}/reminder-sent")
def record_reminder(invoice_id: int, next_attempt_on: date, session: Session = Depends(get_session)):
    state = session.scalar(select(DunningState).where(DunningState.invoice_id == invoice_id))
    if state is None:
        raise HTTPException(404, "no dunning state for invoice")
    state.reminders_sent += 1
    state.next_attempt_on = next_attempt_on
    session.commit()
    return {"reminders_sent": state.reminders_sent}
