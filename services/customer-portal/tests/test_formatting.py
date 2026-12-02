from datetime import date

from portal.formatting import initials, invoice_label, money, nicedate, price, subscription_label


def test_money_uses_symbol_and_grouping():
    assert money(123456, "usd") == "$1,234.56"
    assert money(-4900, "usd") == "−$49.00"
    assert money(500, "chf") == "5.00 CHF"


def test_nicedate_reads_iso_strings():
    assert nicedate("2026-12-09") == "Dec 9, 2026"
    assert nicedate("2026-12-09T06:05:00", with_year=False) == "Dec 9"
    assert nicedate(None) == "—"


def test_subscription_label_flags_pending_cancellation():
    sub = {"status": "active", "cancel_at_period_end": True, "current_period_end": "2026-12-16"}
    assert subscription_label(sub) == ("Ends Dec 16", "warn")
    assert subscription_label({"status": "active", "cancel_at_period_end": False}) == ("Active", "ok")


def test_initials_skips_symbols():
    assert initials("Cedar & Pine Orthodontics") == "CP"


def test_invoice_label_marks_overdue_open_invoices():
    today = date(2026, 12, 2)
    assert invoice_label({"status": "open", "due_at": "2026-10-17T06:00:00"}, today) == ("Overdue", "danger")
    assert invoice_label({"status": "open", "due_at": "2026-12-16T06:00:00"}, today) == ("Due", "warn")
    assert invoice_label({"status": "paid", "due_at": "2026-10-17T06:00:00"}, today) == ("Paid", "ok")


def test_price_drops_zero_cents():
    assert price(4900) == "$49"
    assert price(4950) == "$49.50"
