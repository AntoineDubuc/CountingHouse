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


def fake_billing(pay_status="succeeded"):
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/customers/42":
            return httpx.Response(200, json={"id": 42, "name": "Acme Dental", "currency": "usd"})
        if path == "/customers/42/invoices":
            return httpx.Response(200, json=[INVOICE])
        if path == "/invoices/5" and request.method == "GET":
            return httpx.Response(200, json=INVOICE)
        if path == "/invoices/5/pay":
            return httpx.Response(200, json={"id": 1, "status": pay_status})
        if path == "/customers/42/payment-method":
            return httpx.Response(200, json={"brand": "visa", "last4": "4242", "exp_month": 12, "exp_year": 2030})
        return httpx.Response(404, json={"detail": "not found"})

    return BillingClient(base_url="http://billing", transport=httpx.MockTransport(handler))


@pytest.fixture()
def client():
    def use(pay_status="succeeded"):
        app.dependency_overrides[get_billing] = lambda: fake_billing(pay_status)
        c = TestClient(app)
        c.cookies.set(COOKIE_NAME, make_token(42))
        return c

    yield use
    app.dependency_overrides.clear()


def test_requires_sign_in():
    assert TestClient(app).get("/invoices").status_code == 401


def test_invoice_list_shows_balance(client):
    resp = client().get("/invoices")
    assert resp.status_code == 200
    assert "98.00 USD" in resp.text


def test_pay_success_redirects(client):
    resp = client().post("/invoices/5/pay", follow_redirects=False)
    assert resp.status_code == 303


def test_declined_payment_shows_error(client):
    resp = client("failed").post("/invoices/5/pay")
    assert resp.status_code == 402
    assert "declined" in resp.text
