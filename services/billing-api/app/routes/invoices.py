from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.charging import NoPaymentMethod, charge_invoice
from app.db import get_session
from app.events import publish_invoice_event
from app.models import CreditNote, Invoice
from app.payrail_client import PayRailV1Client, get_payrail
from app.schemas import CreditNoteIn, CreditNoteOut, InvoiceOut, PaymentOut

router = APIRouter(prefix="/invoices", tags=["invoices"])


def _get_invoice(session: Session, invoice_id: int) -> Invoice:
    invoice = session.get(Invoice, invoice_id)
    if invoice is None:
        raise HTTPException(404, "invoice not found")
    return invoice


@router.get("/{invoice_id}", response_model=InvoiceOut)
def get_invoice(invoice_id: int, session: Session = Depends(get_session)):
    return _get_invoice(session, invoice_id)


@router.post("/{invoice_id}/finalize", response_model=InvoiceOut)
def finalize_invoice(invoice_id: int, session: Session = Depends(get_session)):
    invoice = _get_invoice(session, invoice_id)
    if invoice.status != "draft":
        raise HTTPException(409, f"invoice is {invoice.status}")
    invoice.status = "open"
    invoice.issued_at = datetime.utcnow()
    publish_invoice_event("invoice.finalized", invoice)
    session.commit()
    return invoice


@router.post("/{invoice_id}/void", response_model=InvoiceOut)
def void_invoice(invoice_id: int, session: Session = Depends(get_session)):
    invoice = _get_invoice(session, invoice_id)
    if invoice.status not in ("draft", "open"):
        raise HTTPException(409, f"cannot void a {invoice.status} invoice")
    invoice.status = "void"
    invoice.voided_at = datetime.utcnow()
    publish_invoice_event("invoice.voided", invoice)
    session.commit()
    return invoice


@router.post("/{invoice_id}/pay", response_model=PaymentOut)
def pay_invoice(
    invoice_id: int,
    session: Session = Depends(get_session),
    payrail: PayRailV1Client = Depends(get_payrail),
):
    invoice = _get_invoice(session, invoice_id)
    try:
        payment = charge_invoice(session, invoice, payrail, source="portal")
    except NoPaymentMethod:
        raise HTTPException(409, "no payment method on file")
    except ValueError as exc:
        raise HTTPException(409, str(exc))
    session.commit()
    return payment


@router.post("/{invoice_id}/credit-notes", response_model=CreditNoteOut, status_code=201)
def create_credit_note(invoice_id: int, body: CreditNoteIn, session: Session = Depends(get_session)):
    # Credit notes are entered by hand by Finance today. See BACKLOG.md item 3.
    invoice = _get_invoice(session, invoice_id)
    if invoice.status not in ("open", "paid"):
        raise HTTPException(409, f"cannot credit a {invoice.status} invoice")
    if body.amount_cents > invoice.total_cents:
        raise HTTPException(422, "credit exceeds invoice total")
    note = CreditNote(invoice_id=invoice.id, **body.model_dump())
    session.add(note)
    invoice.customer.credit_balance_cents += body.amount_cents
    session.commit()
    return note
