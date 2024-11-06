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


