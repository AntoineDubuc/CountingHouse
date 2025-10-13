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


@dataclass
class DraftInvoice:
    lines: list[DraftLine] = field(default_factory=list)
    subtotal_cents: int = 0
    discount_cents: int = 0
    credit_applied_cents: int = 0
    tax_cents: int = 0
    total_cents: int = 0
    coupon_consumed: bool = False


def days_in_period(start: date, end: date) -> int:
    return max((end - start).days, 1)


def add_interval(start: date, interval: str) -> date:
    if interval == "year":
        try:
            return start.replace(year=start.year + 1)
        except ValueError:  # Feb 29
            return start.replace(year=start.year + 1, day=28)
    month = start.month + 1
    year = start.year + (1 if month > 12 else 0)
    month = 1 if month > 12 else month
    day = min(start.day, 28)
    return date(year, month, day)


def round_half_up(value: float) -> int:
    return int(value + 0.5) if value >= 0 else -int(-value + 0.5)


