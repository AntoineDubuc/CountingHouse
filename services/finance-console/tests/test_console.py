import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from console import auth, main
from console.repo import Repo, get_repo, make_engine

SCHEMA = """
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, email TEXT, tax_rate NUMERIC, credit_balance_cents INTEGER,
  currency TEXT, reseller_id INTEGER, created_at TIMESTAMP);
CREATE TABLE plans (id INTEGER PRIMARY KEY, code TEXT, name TEXT, interval TEXT, unit_amount_cents INTEGER, currency TEXT, active BOOLEAN);
CREATE TABLE subscriptions (id INTEGER PRIMARY KEY, customer_id INTEGER, plan_id INTEGER, status TEXT, quantity INTEGER,
  current_period_start DATE, current_period_end DATE, trial_end DATE, cancel_at_period_end BOOLEAN);
CREATE TABLE invoices (id INTEGER PRIMARY KEY, number TEXT, customer_id INTEGER, status TEXT, currency TEXT, subtotal_cents INTEGER,
  discount_cents INTEGER, credit_applied_cents INTEGER, tax_cents INTEGER, total_cents INTEGER, period_start DATE, period_end DATE,
  issued_at TIMESTAMP, due_at TIMESTAMP, paid_at TIMESTAMP);
CREATE TABLE invoice_lines (id INTEGER PRIMARY KEY, invoice_id INTEGER, description TEXT, quantity INTEGER,
  unit_amount_cents INTEGER, amount_cents INTEGER, proration BOOLEAN);
CREATE TABLE payments (id INTEGER PRIMARY KEY, invoice_id INTEGER, amount_cents INTEGER, currency TEXT, status TEXT,
  attempt_number INTEGER, attempted_at TIMESTAMP, failure_code TEXT, refunded_cents INTEGER, source TEXT, payrail_v1_charge_id TEXT);
CREATE TABLE payment_methods (id INTEGER PRIMARY KEY, customer_id INTEGER, brand TEXT, last4 TEXT, exp_month INTEGER, exp_year INTEGER, is_default BOOLEAN);
CREATE TABLE credit_notes (id INTEGER PRIMARY KEY, invoice_id INTEGER, amount_cents INTEGER, reason TEXT, memo TEXT, created_by TEXT, created_at TIMESTAMP);
CREATE TABLE dunning_state (id INTEGER PRIMARY KEY, invoice_id INTEGER, attempts INTEGER, last_attempt_at TIMESTAMP,
  next_attempt_on DATE, reminders_sent INTEGER, closed BOOLEAN);
INSERT INTO customers VALUES (1, 'Acme Dental', 'billing@acme-dental.example', 0, 0, 'usd', NULL, '2026-02-09 09:00:00');
INSERT INTO customers VALUES (2, 'Seaside Smiles', 'billing@seasidesmiles.example', 0, 0, 'usd', NULL, '2026-06-03 09:00:00');
INSERT INTO plans VALUES (1, 'team-m', 'Team (monthly)', 'month', 4900, 'usd', 1);
INSERT INTO plans VALUES (2, 'starter-m', 'Starter (monthly)', 'month', 2900, 'usd', 1);
INSERT INTO subscriptions VALUES (1, 1, 1, 'active', 3, '2026-11-09', '2026-12-09', NULL, 0);
INSERT INTO subscriptions VALUES (2, 2, 2, 'active', 2, '2026-11-03', '2026-12-03', NULL, 0);
INSERT INTO invoices VALUES (1, 'INV-202610-00009', 1, 'paid', 'usd', 14700, 0, 0, 0, 14700, '2026-10-09', '2026-11-09',
  '2026-11-09 06:00:00', '2026-11-23 06:00:00', '2026-11-09 06:05:00');
INSERT INTO invoices VALUES (2, 'INV-202610-00003', 2, 'open', 'usd', 5800, 0, 0, 0, 5800, '2026-10-03', '2026-11-03',
  '2026-11-03 06:00:00', '2026-11-17 06:00:00', NULL);
INSERT INTO invoice_lines VALUES (1, 1, 'Team (monthly)', 3, 4900, 14700, 0);
INSERT INTO payments VALUES (1, 1, 14700, 'usd', 'succeeded', 1, '2026-11-09 06:05:00', NULL, 4900, 'billing_run', 'ch_v1_x');
INSERT INTO payments VALUES (2, 2, 5800, 'usd', 'failed', 1, '2026-11-03 06:05:00', 'card_declined', 0, 'billing_run', NULL);
INSERT INTO payment_methods VALUES (1, 1, 'visa', '4242', 12, 2029, 1);
INSERT INTO dunning_state VALUES (1, 2, 1, '2026-11-03 06:05:00', NULL, 0, 0);
"""


@pytest.fixture()
def client(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'billing.db'}")
    with engine.begin() as conn:
        for stmt in SCHEMA.strip().split(";"):
            if stmt.strip():
                conn.execute(text(stmt))
    main.app.dependency_overrides[get_repo] = lambda: Repo(engine)
    c = TestClient(main.app)
    c.cookies.set(auth.COOKIE_NAME, auth.make_session(auth.DEMO_STAFF))
    yield c
    main.app.dependency_overrides.clear()


def test_pages_require_sign_in():
    resp = TestClient(main.app).get("/", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/signin"


def test_sign_in_sets_session():
    resp = TestClient(main.app).post("/signin", follow_redirects=False)
    assert resp.status_code == 303
    assert auth.COOKIE_NAME in resp.headers["set-cookie"]


def test_forged_session_rejected():
    token = auth.make_session("raj.p")
    assert auth.read_session(token[:-1] + ("0" if token[-1] != "0" else "1")) is None
    assert auth.read_session("garbage") is None
    assert auth.read_session(auth.make_session("raj.p", ttl=-5)) is None


def test_dashboard_shows_mrr_and_outstanding(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "$205.00" in resp.text  # 3 x $49 + 2 x $29
    assert "$58.00" in resp.text  # Seaside's open invoice


def test_customer_list_flags_past_due(client):
    resp = client.get("/customers")
    assert resp.status_code == 200
    assert 'data-status="Past due"' in resp.text
    assert 'data-status="Active"' in resp.text


def test_customer_detail_shows_refund_and_card(client):
    resp = client.get("/customers/1")
    assert resp.status_code == 200
    assert "−$49.00" in resp.text
    assert "Visa •••• 4242" in resp.text


def test_unknown_customer_is_404(client):
    assert client.get("/customers/999").status_code == 404


def test_invoice_payments_and_collections_pages(client):
    assert "Team (monthly)" in client.get("/invoices/1").text
    assert client.get("/invoices").status_code == 200
    assert "card declined" in client.get("/payments").text
    collections = client.get("/collections").text
    assert "Seaside Smiles" in collections and "Card declined" in collections


def test_placeholder_pages_render(client):
    assert client.get("/reports").status_code == 200
    assert "March 31, 2027" in client.get("/settings").text
