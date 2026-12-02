"""Display helpers for console templates."""
from datetime import date, datetime
from typing import Optional

SYMBOLS = {"usd": "$", "cad": "CA$", "eur": "€", "gbp": "£"}

# Subscription states as a customer should read them.
SUBSCRIPTION_LABELS = {
    "active": ("Active", "ok"),
    "trialing": ("Free trial", "info"),
    "past_due": ("Past due", "warn"),
    "canceled": ("Canceled", "muted"),
}

INVOICE_LABELS = {
    "paid": ("Paid", "ok"),
    "open": ("Due", "warn"),
    "draft": ("Draft", "muted"),
    "void": ("Void", "muted"),
    "uncollectible": ("Unpaid", "danger"),
}


def money(cents: Optional[int], currency: str = "usd") -> str:
    amount = (cents or 0) / 100
    symbol = SYMBOLS.get((currency or "usd").lower())
    sign = "−" if amount < 0 else ""
    if symbol:
        return f"{sign}{symbol}{abs(amount):,.2f}"
    return f"{sign}{abs(amount):,.2f} {currency.upper()}"


def price(cents: Optional[int], currency: str = "usd") -> str:
    """Like money(), but drops ".00" on whole amounts: $49 rather than $49.00."""
    text = money(cents, currency)
    return text.replace(".00", "", 1) if (cents or 0) % 100 == 0 else text


def _as_date(value) -> Optional[date]:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return datetime.fromisoformat(str(value)).date()


def nicedate(value, with_year: bool = True) -> str:
    d = _as_date(value)
    if d is None:
        return "—"
    return f"{d:%b} {d.day}, {d.year}" if with_year else f"{d:%b} {d.day}"


def subscription_label(sub: dict) -> tuple[str, str]:
    if sub.get("status") == "active" and sub.get("cancel_at_period_end"):
        return ("Ends " + nicedate(sub["current_period_end"], with_year=False), "warn")
    return SUBSCRIPTION_LABELS.get(sub.get("status", ""), (sub.get("status", "").title(), "muted"))


def invoice_label(invoice: dict, today: Optional[date] = None) -> tuple[str, str]:
    status = invoice.get("status", "")
    due = _as_date(invoice.get("due_at"))
    if status == "open" and due and due < (today or date.today()):
        return ("Overdue", "danger")
    return INVOICE_LABELS.get(status, (status.title(), "muted"))


def interval_word(interval: str) -> str:
    return "year" if interval == "year" else "month"


def initials(name: str) -> str:
    parts = [p for p in name.replace("&", " ").split() if p[:1].isalpha()]
    return "".join(p[0] for p in parts[:2]).upper() or "?"


def pct(value) -> str:
    if value is None:
        return "—"
    return f"{value * 100:+.0f}%" if abs(value) >= 0.005 else "0%"


def compact(cents: int, currency: str = "usd") -> str:
    """$12.4k style for chart labels."""
    amount = (cents or 0) / 100
    symbol = SYMBOLS.get(currency, "")
    if abs(amount) >= 1000:
        return f"{symbol}{amount / 1000:.1f}k"
    return f"{symbol}{amount:.0f}"


def datetimefmt(value) -> str:
    if value is None:
        return "—"
    if not isinstance(value, datetime):
        value = datetime.fromisoformat(str(value))
    return f"{value:%b} {value.day}, {value.year}"


def register(env) -> None:
    env.filters["pct"] = pct
    env.filters["compact"] = compact
    env.filters["datetimefmt"] = datetimefmt
    env.filters["money"] = money
    env.filters["price"] = price
    env.filters["nicedate"] = nicedate
    env.filters["interval_word"] = interval_word
    env.filters["initials"] = initials
    env.globals["subscription_label"] = subscription_label
    env.globals["invoice_label"] = invoice_label
