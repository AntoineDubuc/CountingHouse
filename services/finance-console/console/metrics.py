"""Finance numbers derived from billing rows. Pure functions, no database."""
from collections import defaultdict
from datetime import date, datetime
from typing import Iterable, Optional

LIVE = ("active", "trialing")


def as_date(value) -> Optional[date]:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return datetime.fromisoformat(str(value)).date()


def monthly_value_cents(sub: dict) -> int:
    """What a subscription is worth per month (annual plans spread over 12)."""
    amount = sub["unit_amount_cents"] * sub["quantity"]
    return round(amount / 12) if sub["interval"] == "year" else amount


def is_live(sub: dict) -> bool:
    return sub["status"] in LIVE


def mrr_cents(subs: Iterable[dict]) -> int:
    return sum(monthly_value_cents(s) for s in subs if is_live(s))


def account_status(sub: Optional[dict], overdue: bool) -> tuple[str, str]:
    """How Finance should read an account: (label, tone)."""
    if sub is None:
        return ("No plan", "muted")
    if sub["status"] == "canceled":
        return ("Canceled", "muted")
    if overdue:
        return ("Past due", "danger")
    if sub["status"] == "trialing":
        return ("Trial", "info")
    if sub["cancel_at_period_end"]:
        return ("Canceling", "warn")
    return ("Active", "ok")


def latest_subscription(subs: list[dict]) -> Optional[dict]:
    live = [s for s in subs if s["status"] != "canceled"]
    pool = live or subs
    return max(pool, key=lambda s: s["id"]) if pool else None


def month_starts(today: date, count: int = 12) -> list[date]:
    """The first day of the last ``count`` months, oldest first, ending with this month."""
    months = []
    y, m = today.year, today.month
    for _ in range(count):
        months.append(date(y, m, 1))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return list(reversed(months))


def monthly_series(invoices: list[dict], payments: list[dict], today: date, count: int = 12) -> list[dict]:
    """Billed (invoices issued) and collected (successful payments net of refunds) per month."""
    billed: dict[date, int] = defaultdict(int)
    collected: dict[date, int] = defaultdict(int)
    for inv in invoices:
        issued = as_date(inv.get("issued_at"))
        if issued and inv["status"] in ("open", "paid", "uncollectible"):
            billed[issued.replace(day=1)] += inv["total_cents"]
    for pay in payments:
        when = as_date(pay.get("attempted_at"))
        if when and pay["status"] in ("succeeded", "refunded"):
            collected[when.replace(day=1)] += pay["amount_cents"] - (pay["refunded_cents"] or 0)
    return [{"month": m, "billed": billed[m], "collected": collected[m]} for m in month_starts(today, count)]


def plan_mix(subs: list[dict]) -> list[dict]:
    """MRR by plan family (Starter / Team / Practice Plus), biggest first."""
    totals: dict[str, dict] = {}
    for s in subs:
        if not is_live(s):
            continue
        family = s["plan_name"].split(" (")[0]
        row = totals.setdefault(family, {"plan": family, "mrr": 0, "subscriptions": 0, "seats": 0})
        row["mrr"] += monthly_value_cents(s)
        row["subscriptions"] += 1
        row["seats"] += s["quantity"]
    rows = sorted(totals.values(), key=lambda r: r["mrr"], reverse=True)
    total = sum(r["mrr"] for r in rows) or 1
    for r in rows:
        r["share"] = r["mrr"] / total
    return rows


def upcoming_renewals(subs: list[dict], today: date, days: int = 30) -> list[dict]:
    rows = []
    for s in subs:
        end = as_date(s["current_period_end"])
        if is_live(s) and not s["cancel_at_period_end"] and end and 0 <= (end - today).days <= days:
            rows.append({**s, "renews_on": end, "amount": s["unit_amount_cents"] * s["quantity"]})
    return sorted(rows, key=lambda r: r["renews_on"])


def change_pct(current: int, previous: int) -> Optional[float]:
    if not previous:
        return None
    return (current - previous) / previous
