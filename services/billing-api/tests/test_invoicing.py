from datetime import date
from types import SimpleNamespace

from app.invoicing import build_invoice


def test_simple_monthly_invoice():
    plan = SimpleNamespace(name="Starter", interval="month", unit_amount_cents=4900, minimum_charge_cents=0)
    sub = SimpleNamespace(trial_end=None, quantity=2, plan_changed_on=None, previous_quantity=None, coupon_months_used=0)
    customer = SimpleNamespace(credit_balance_cents=0, tax_rate=0)
    draft = build_invoice(sub, plan, date(2026, 9, 1), date(2026, 10, 1), customer)
    assert draft.total_cents == 9800
