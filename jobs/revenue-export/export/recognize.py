"""Revenue recognition rules for the month-end export.

Monthly invoices: recognized in the month paid.
Annual invoices: recognized evenly across the service period (by day).
Settlement date comes from the PayRail v1 charge id, which embeds it:
    ch_v1_<YYYYMMDD>_<hex>
"""
from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional


@dataclass
class RevenueRow:
    invoice_number: str
    customer_id: int
    currency: str
    recognized_cents: int
    deferred_cents: int
    tax_cents: int
    settlement_date: Optional[date]
    kind: str


def settlement_date_from_charge(charge_id: Optional[str]) -> Optional[date]:
    if not charge_id or not charge_id.startswith("ch_v1_"):
        return None
    try:
        return datetime.strptime(charge_id.split("_")[2], "%Y%m%d").date()
    except (IndexError, ValueError):
        return None


def overlap_days(a_start: date, a_end: date, b_start: date, b_end: date) -> int:
    return max((min(a_end, b_end) - max(a_start, b_start)).days, 0)


