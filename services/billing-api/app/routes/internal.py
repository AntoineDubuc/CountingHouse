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


