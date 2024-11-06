from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Customer, Invoice, PaymentMethod
from app.payrail_client import PayRailError, PayRailV1Client, get_payrail
from app.schemas import CardIn, CustomerIn, CustomerOut, InvoiceOut, PaymentMethodOut

router = APIRouter(prefix="/customers", tags=["customers"])


