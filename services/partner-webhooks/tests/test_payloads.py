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
