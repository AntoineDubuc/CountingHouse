import pytest

from webhooks.payloads import build_payload

EVENT = {
    "type": "invoice.paid",
    "reseller_id": 7,
    "invoice": {
        "id": 1,
        "number": "INV-202609-00001",
        "status": "paid",
        "customer_id": 42,
        "customer_name": "Acme Dental",
        "total_cents": 9800,
        "currency": "usd",
        "period_start": "2026-09-01",
        "period_end": "2026-10-01",
    },
    "payment": {
        "id": 3,
        "amount_cents": 9800,
        "currency": "usd",
        "status": "succeeded",
        "attempt_number": 1,
        "payrail_v1_charge_id": "ch_v1_20260902_ab12cd34",
        "payrail_v1_status": "succeeded",
        "failure_code": None,
    },
}


