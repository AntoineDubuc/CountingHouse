from datetime import date, datetime

from console import metrics


def sub(**kw):
    base = {"id": 1, "status": "active", "quantity": 2, "unit_amount_cents": 4900, "interval": "month",
            "cancel_at_period_end": False, "plan_name": "Team (monthly)", "current_period_end": date(2026, 12, 9)}
    return {**base, **kw}


def test_monthly_value_spreads_annual_plans():
    assert metrics.monthly_value_cents(sub()) == 9800
    assert metrics.monthly_value_cents(sub(interval="year", unit_amount_cents=49000, quantity=3)) == 12250


def test_mrr_counts_only_live_subscriptions():
    assert metrics.mrr_cents([sub(), sub(status="canceled"), sub(status="trialing")]) == 19600


def test_account_status_priorities():
    assert metrics.account_status(None, False) == ("No plan", "muted")
    assert metrics.account_status(sub(status="canceled"), True) == ("Canceled", "muted")
    assert metrics.account_status(sub(cancel_at_period_end=True), True) == ("Past due", "danger")
    assert metrics.account_status(sub(cancel_at_period_end=True), False) == ("Canceling", "warn")
    assert metrics.account_status(sub(), False) == ("Active", "ok")


def test_latest_subscription_prefers_live():
    assert metrics.latest_subscription([sub(id=1), sub(id=2, status="canceled")])["id"] == 1
    assert metrics.latest_subscription([sub(id=1, status="canceled"), sub(id=2, status="canceled")])["id"] == 2
    assert metrics.latest_subscription([]) is None


def test_month_starts_crosses_year_boundary():
    assert metrics.month_starts(date(2026, 2, 14), 3) == [date(2025, 12, 1), date(2026, 1, 1), date(2026, 2, 1)]


def test_monthly_series_nets_refunds_and_skips_failures():
    invoices = [{"status": "paid", "total_cents": 9800, "issued_at": datetime(2026, 11, 9, 6)},
                {"status": "void", "total_cents": 500, "issued_at": datetime(2026, 11, 9, 6)}]
    payments = [{"status": "succeeded", "amount_cents": 9800, "refunded_cents": 4900, "attempted_at": datetime(2026, 11, 9, 6)},
                {"status": "failed", "amount_cents": 9800, "refunded_cents": 0, "attempted_at": datetime(2026, 11, 10, 6)}]
    series = metrics.monthly_series(invoices, payments, date(2026, 12, 2), 2)
    assert series == [{"month": date(2026, 11, 1), "billed": 9800, "collected": 4900},
                      {"month": date(2026, 12, 1), "billed": 0, "collected": 0}]


def test_plan_mix_groups_by_family():
    mix = metrics.plan_mix([sub(), sub(plan_name="Team (annual)", interval="year", unit_amount_cents=48000, quantity=1),
                            sub(plan_name="Starter (monthly)", unit_amount_cents=2900, quantity=1)])
    assert [m["plan"] for m in mix] == ["Team", "Starter"]
    assert mix[0]["mrr"] == 9800 + 4000
    assert round(sum(m["share"] for m in mix), 6) == 1


def test_upcoming_renewals_skips_canceling_and_far_dates():
    rows = metrics.upcoming_renewals(
        [sub(id=1), sub(id=2, cancel_at_period_end=True), sub(id=3, current_period_end=date(2027, 3, 1))],
        date(2026, 12, 2),
    )
    assert [r["id"] for r in rows] == [1]
    assert rows[0]["amount"] == 9800
