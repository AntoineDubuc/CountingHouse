import httpx
import pytest
from fastapi.testclient import TestClient

from portal.auth import COOKIE_NAME, make_token
from portal.billing_client import BillingClient, get_billing
from portal.main import app

INVOICE = {
    "id": 5, "number": "INV-202609-00005", "customer_id": 42, "status": "open", "currency": "usd",
    "subtotal_cents": 9800, "discount_cents": 0, "credit_applied_cents": 0, "tax_cents": 0, "total_cents": 9800,
    "period_start": "2026-09-01", "period_end": "2026-10-01", "due_at": None, "paid_at": None,
    "lines": [{"description": "Starter", "quantity": 2, "unit_amount_cents": 4900, "amount_cents": 9800, "proration": False}],
}


