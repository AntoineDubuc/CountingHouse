from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.events import publish_invoice_event
from app.models import DunningState, Invoice, Payment, PaymentMethod
from app.payrail_client import PayRailError, PayRailV1Client


class NoPaymentMethod(Exception):
    pass


