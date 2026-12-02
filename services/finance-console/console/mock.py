"""Placeholder content for console screens that have no data source yet.

Internal notes, the revenue-export history and the finance team list are not
stored anywhere today. These fill those screens so the console reads like the
finished product; anything that would change data is marked ``data-mock`` in
the templates and only shows a "coming soon" notice.
"""
from datetime import date

FINANCE_TEAM = [
    {"name": "Raj Patel", "email": "raj.p@larkfield.example", "role": "Finance operations", "access": "Admin"},
    {"name": "Dana Kowalski", "email": "dana.k@larkfield.example", "role": "Engineering lead", "access": "Admin"},
    {"name": "Mia Laurent", "email": "mia.l@larkfield.example", "role": "Partnerships", "access": "Read only"},
    {"name": "Owen Brandt", "email": "owen.b@larkfield.example", "role": "Operations", "access": "Read only"},
]

NOTES = [
    ("Raj Patel", "Prefers invoices sent to the practice manager as well. Asked about annual pricing in Q3."),
    ("Mia Laurent", "Referred by a partner. Renewal call booked for January."),
    ("Raj Patel", "Called about a duplicate charge; confirmed only one charge settled."),
]


def account_notes(customer: dict) -> list[dict]:
    author, text = NOTES[customer["id"] % len(NOTES)]
    return [{"author": author, "text": text, "when": "3 weeks ago"}]


def revenue_exports(today: date, count: int = 6) -> list[dict]:
    """The monthly revenue files Finance uploads to the accounting system."""
    rows = []
    y, m = today.year, today.month
    for i in range(count):
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        month = date(y, m, 1)
        rows.append(
            {
                "month": month,
                "file": f"revenue-{month:%Y-%m}.csv",
                "status": ("Needs review", "warn") if i == 0 else ("Uploaded", "ok"),
                "fixes": 0 if i == 0 else [18, 22, 19, 24, 21][i % 5],
            }
        )
    return rows
