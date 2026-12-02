"""A customer's account history, assembled from billing rows."""
from datetime import datetime, time
from typing import Optional

from console.metrics import as_date


def _when(value) -> datetime:
    if isinstance(value, datetime):
        return value
    d = as_date(value)
    return datetime.combine(d, time()) if d else datetime.min


def timeline(customer: dict, sub: Optional[dict], invoices: list[dict], payments: list[dict], credit_notes: list[dict]) -> list[dict]:
    """Newest first. Each event: when, kind (ok/warn/danger/info/muted), title, detail."""
    events = []
    if customer.get("created_at"):
        detail = f"{sub['plan_name']}, {sub['quantity']} seat{'s' if sub['quantity'] != 1 else ''}" if sub else ""
        events.append({"when": _when(customer["created_at"]), "kind": "info", "title": "Became a customer", "detail": detail})
    for inv in invoices:
        if inv.get("issued_at"):
            events.append({"when": _when(inv["issued_at"]), "kind": "muted", "title": f"Invoice {inv['number']} issued",
                           "detail": None, "amount": inv["total_cents"], "currency": inv["currency"]})
    for p in payments:
        when = _when(p["attempted_at"])
        if p["status"] == "failed":
            events.append({"when": when, "kind": "danger", "title": "Payment failed",
                           "detail": f"{p['invoice_number']} · {(p['failure_code'] or 'processor_error').replace('_', ' ')}",
                           "amount": p["amount_cents"], "currency": p["currency"]})
        else:
            events.append({"when": when, "kind": "ok", "title": "Payment received", "detail": p["invoice_number"],
                           "amount": p["amount_cents"], "currency": p["currency"]})
        if p["refunded_cents"]:
            # billing-api keeps no refund date, so the refund is shown with its payment.
            events.append({"when": when, "kind": "warn", "title": "Refund issued", "detail": f"against {p['invoice_number']}",
                           "amount": -p["refunded_cents"], "currency": p["currency"]})
    for cn in credit_notes:
        events.append({"when": _when(cn["created_at"]), "kind": "info", "title": "Credit note",
                       "detail": f"{cn['reason'].replace('_', ' ')} · by {cn['created_by']}",
                       "amount": -cn["amount_cents"], "currency": "usd"})
    return sorted(events, key=lambda e: e["when"], reverse=True)
