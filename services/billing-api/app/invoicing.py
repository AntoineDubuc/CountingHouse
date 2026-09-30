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


def build_invoice(
    sub: Subscription,
    plan: Plan,
    period_start: date,
    period_end: date,
    customer: Customer,
    coupon: Optional[Coupon] = None,
    pending_plan: Optional[Plan] = None,
    reseller_discount_pct: float = 0.0,
    tax_exempt: bool = False,
) -> DraftInvoice:
    draft = DraftInvoice()
    period_days = days_in_period(period_start, period_end)

    # Trials: nothing to bill until the trial ends inside this period.
    if sub.trial_end and sub.trial_end >= period_end:
        draft.lines.append(DraftLine(f"{plan.name} (trial)", sub.quantity, 0, 0))
        return draft
    billable_start = period_start
    if sub.trial_end and period_start < sub.trial_end < period_end:
        billable_start = sub.trial_end

    # Plan change mid-period: credit unused time on the old plan, charge the
    # remainder on the new one. Upgrades prorate; downgrades take effect at
    # period end unless the old plan was annual.
    if pending_plan and sub.plan_changed_on and period_start <= sub.plan_changed_on < period_end:
        used_days = (sub.plan_changed_on - billable_start).days
        remaining_days = period_days - used_days - (billable_start - period_start).days
        is_upgrade = pending_plan.unit_amount_cents > plan.unit_amount_cents
        if is_upgrade or plan.interval == "year":
            old_qty = sub.previous_quantity or sub.quantity
            unused = round_half_up(plan.unit_amount_cents * old_qty * remaining_days / period_days)
            draft.lines.append(
                DraftLine(f"Unused time on {plan.name}", old_qty, -plan.unit_amount_cents, -unused, proration=True)
            )
            new_amount = round_half_up(pending_plan.unit_amount_cents * sub.quantity * remaining_days / period_days)
            if pending_plan.interval != plan.interval:
                # Monthly -> annual: charge the full annual price from the change date.
                if pending_plan.interval == "year":
                    new_amount = pending_plan.unit_amount_cents * sub.quantity
                else:
                    new_amount = round_half_up(pending_plan.unit_amount_cents * sub.quantity * remaining_days / 30)
            draft.lines.append(
                DraftLine(
                    f"Remaining time on {pending_plan.name}",
                    sub.quantity,
                    pending_plan.unit_amount_cents,
                    new_amount,
                    proration=True,
                )
            )
            if used_days > 0:
                used_amount = round_half_up(plan.unit_amount_cents * old_qty * used_days / period_days)
                draft.lines.append(DraftLine(f"{plan.name} ({used_days} days)", old_qty, plan.unit_amount_cents, used_amount))
        else:
            draft.lines.append(
                DraftLine(plan.name, sub.quantity, plan.unit_amount_cents, plan.unit_amount_cents * sub.quantity)
            )
    elif sub.previous_quantity is not None and sub.previous_quantity != sub.quantity and sub.plan_changed_on:
        # Seat change mid-period.
        remaining_days = (period_end - sub.plan_changed_on).days
        delta = sub.quantity - sub.previous_quantity
        prorated = round_half_up(plan.unit_amount_cents * delta * remaining_days / period_days)
        draft.lines.append(DraftLine(plan.name, sub.previous_quantity, plan.unit_amount_cents, plan.unit_amount_cents * sub.previous_quantity))
        if delta > 0:
            draft.lines.append(DraftLine(f"Additional seats ({delta})", delta, plan.unit_amount_cents, prorated, proration=True))
        elif plan.interval == "year":
            draft.lines.append(DraftLine(f"Removed seats ({-delta})", delta, plan.unit_amount_cents, prorated, proration=True))
    else:
        amount = plan.unit_amount_cents * sub.quantity
        if billable_start != period_start:
            amount = round_half_up(amount * (period_end - billable_start).days / period_days)
        draft.lines.append(DraftLine(plan.name, sub.quantity, plan.unit_amount_cents, amount, proration=billable_start != period_start))

    draft.subtotal_cents = sum(line.amount_cents for line in draft.lines)

    # Coupons.
    if coupon:
        applies = coupon.applies_to_annual or plan.interval == "month"
        if coupon.duration == "repeating" and coupon.duration_in_months is not None:
            applies = applies and sub.coupon_months_used < coupon.duration_in_months
        elif coupon.duration == "once":
            applies = applies and sub.coupon_months_used == 0
        if applies and draft.subtotal_cents > 0:
            if coupon.percent_off:
                draft.discount_cents = round_half_up(draft.subtotal_cents * float(coupon.percent_off) / 100)
            elif coupon.amount_off_cents:
                draft.discount_cents = min(coupon.amount_off_cents, draft.subtotal_cents)
            draft.coupon_consumed = True

    # Reseller pricing stacks after coupons, never on prorated credits.
    if reseller_discount_pct and draft.subtotal_cents > 0:
        eligible = sum(l.amount_cents for l in draft.lines if l.amount_cents > 0) - draft.discount_cents
        if eligible > 0:
            draft.discount_cents += round_half_up(eligible * reseller_discount_pct / 100)

    net = draft.subtotal_cents - draft.discount_cents

    # Minimum charge applies to positive invoices only.
    if 0 < net < plan.minimum_charge_cents:
        top_up = plan.minimum_charge_cents - net
        draft.lines.append(DraftLine("Minimum charge adjustment", 1, top_up, top_up, kind="adjustment"))
        draft.subtotal_cents += top_up
        net = plan.minimum_charge_cents

    # Negative totals become customer credit rather than a refund.
    if net < 0:
        draft.credit_applied_cents = net
        net = 0
    elif customer.credit_balance_cents > 0:
        draft.credit_applied_cents = min(customer.credit_balance_cents, net)
        net -= draft.credit_applied_cents

    if not tax_exempt and customer.tax_rate:
        draft.tax_cents = round_half_up(net * float(customer.tax_rate))
    draft.total_cents = net + draft.tax_cents
    return draft


def next_invoice_number(session: Session, on: date) -> str:
    prefix = f"INV-{on:%Y%m}-"
    count = session.scalar(select(func.count(Invoice.id)).where(Invoice.number.like(f"{prefix}%"))) or 0
    return f"{prefix}{count + 1:05d}"


def persist_invoice(session: Session, sub: Subscription, draft: DraftInvoice, period_start: date, period_end: date) -> Invoice:
    now = datetime.utcnow()
    invoice = Invoice(
        number=next_invoice_number(session, period_start),
        customer_id=sub.customer_id,
        subscription_id=sub.id,
        status="draft",
        currency=sub.plan.currency,
        subtotal_cents=draft.subtotal_cents,
        discount_cents=draft.discount_cents,
        credit_applied_cents=draft.credit_applied_cents,
        tax_cents=draft.tax_cents,
        total_cents=draft.total_cents,
        period_start=period_start,
        period_end=period_end,
        service_interval=sub.plan.interval,
        issued_at=now,
        due_at=now + timedelta(days=settings.invoice_due_days),
    )
    for line in draft.lines:
        invoice.lines.append(
            InvoiceLine(
                description=line.description,
                quantity=line.quantity,
                unit_amount_cents=line.unit_amount_cents,
                amount_cents=line.amount_cents,
                proration=line.proration,
                kind=line.kind,
            )
        )
    session.add(invoice)
    return invoice


def invoice_subscription(session: Session, sub: Subscription) -> Invoice:
    customer = sub.customer
    reseller = customer.reseller
    draft = build_invoice(
        sub,
        sub.plan,
        sub.current_period_start,
        sub.current_period_end,
        customer,
        coupon=sub.coupon,
        pending_plan=sub.pending_plan,
        reseller_discount_pct=float(reseller.commission_pct) if reseller else 0.0,
        tax_exempt=bool(reseller and reseller.tax_exempt),
    )
    invoice = persist_invoice(session, sub, draft, sub.current_period_start, sub.current_period_end)

    # Roll state forward.
    if draft.coupon_consumed:
        sub.coupon_months_used += 1
    if draft.credit_applied_cents > 0:
        customer.credit_balance_cents -= draft.credit_applied_cents
    elif draft.credit_applied_cents < 0:
        customer.credit_balance_cents += -draft.credit_applied_cents
    if sub.pending_plan_id:
        sub.plan_id = sub.pending_plan_id
        sub.pending_plan_id = None
    sub.plan_changed_on = None
    sub.previous_quantity = None
    if sub.cancel_at_period_end:
        sub.status = "canceled"
    else:
        sub.current_period_start = sub.current_period_end
        sub.current_period_end = add_interval(sub.current_period_end, sub.plan.interval)
    return invoice
