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


