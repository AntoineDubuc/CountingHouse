"""Invoice generation for subscription periods.

build_invoice() has grown a branch for every pricing rule we've added since
2022 (trials, coupons, plan changes, quantity changes, reseller pricing,
annual plans, minimum charges, credit balances). See BACKLOG.md item 8.
"""
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Coupon, Customer, Invoice, InvoiceLine, Plan, Subscription


@dataclass
class DraftLine:
    description: str
    quantity: int
    unit_amount_cents: int
    amount_cents: int
    proration: bool = False
    kind: str = "subscription"


