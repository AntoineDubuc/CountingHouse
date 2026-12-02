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


CUSTOMER = {"id": 42, "name": "Acme Dental", "email": "billing@acme-dental.example", "currency": "usd", "credit_balance_cents": 0}
PLANS = [
    {"id": 1, "code": "starter-m", "name": "Starter (monthly)", "interval": "month", "unit_amount_cents": 2900, "currency": "usd"},
    {"id": 2, "code": "team-m", "name": "Team (monthly)", "interval": "month", "unit_amount_cents": 4900, "currency": "usd"},
    {"id": 3, "code": "team-y", "name": "Team (annual)", "interval": "year", "unit_amount_cents": 49000, "currency": "usd"},
]
SUBSCRIPTION = {
    "id": 7, "customer_id": 42, "plan_id": 2, "status": "active", "quantity": 3,
    "current_period_start": "2026-11-09", "current_period_end": "2026-12-09", "trial_end": None,
    "cancel_at_period_end": False, "plan": PLANS[1],
}


def fake_billing(pay_status="succeeded"):
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/customers/42":
            return httpx.Response(200, json=CUSTOMER)
        if path == "/customers/42/subscriptions":
            return httpx.Response(200, json=[SUBSCRIPTION])
        if path == "/plans":
            return httpx.Response(200, json=PLANS)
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
    assert "$98.00" in resp.text


def test_pay_success_redirects(client):
    resp = client().post("/invoices/5/pay", follow_redirects=False)
    assert resp.status_code == 303


def test_declined_payment_shows_error(client):
    resp = client("failed").post("/invoices/5/pay")
    assert resp.status_code == 402
    assert "declined" in resp.text


def test_overview_shows_plan_and_next_payment(client):
    resp = client().get("/")
    assert resp.status_code == 200
    assert "Team" in resp.text
    assert "$147.00" in resp.text  # 3 seats x $49
    assert "Dec 9, 2026" in resp.text
    assert "$98.00 is due" in resp.text


def test_plan_page_lists_same_interval_plans_and_marks_current(client):
    resp = client().get("/plan")
    assert resp.status_code == 200
    assert "Switch to Starter" in resp.text
    assert "Team (annual)" not in resp.text
    assert "Your plan</button>" in resp.text


def test_team_page_shows_one_member_per_seat(client):
    resp = client().get("/team")
    assert resp.status_code == 200
    assert resp.text.count('data-mock="Managing members"') == 3


def test_settings_page_renders(client):
    resp = client().get("/settings")
    assert resp.status_code == 200
    assert "billing@acme-dental.example" in resp.text


def test_login_redirects_to_overview():
    resp = TestClient(app).get(f"/login/{make_token(42)}", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/"


def test_logout_clears_session():
    resp = TestClient(app).get("/logout", follow_redirects=False)
    assert resp.status_code == 303
    assert COOKIE_NAME in resp.headers.get("set-cookie", "")
