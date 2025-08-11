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


def recognize_monthly(row: dict) -> RevenueRow:
    net = row["subtotal_cents"] - row["discount_cents"] - row["refunded_cents"]
    return RevenueRow(
        invoice_number=row["invoice_number"],
        customer_id=row["customer_id"],
        currency=row["currency"],
        recognized_cents=net,
        deferred_cents=0,
        tax_cents=row["tax_cents"],
        settlement_date=settlement_date_from_charge(row["payrail_v1_charge_id"]),
        kind="monthly",
    )


def recognize_annual(row: dict, month_start: date, month_end: date, paid_this_month: bool) -> RevenueRow:
    net = row["subtotal_cents"] - row["discount_cents"]
    total_days = max((row["period_end"] - row["period_start"]).days, 1)
    days = overlap_days(row["period_start"], row["period_end"], month_start, month_end)
    recognized = round(net * days / total_days)
    deferred = net - recognized if paid_this_month else 0
    return RevenueRow(
        invoice_number=row["invoice_number"],
        customer_id=row["customer_id"],
        currency=row["currency"],
        recognized_cents=recognized,
        deferred_cents=deferred,
        tax_cents=row["tax_cents"] if paid_this_month else 0,
        settlement_date=settlement_date_from_charge(row["payrail_v1_charge_id"]),
        kind="annual",
    )
