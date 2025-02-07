import csv
from datetime import date
from pathlib import Path

from export.recognize import RevenueRow

COLUMNS = [
    "invoice_number",
    "customer_id",
    "currency",
    "recognized_cents",
    "deferred_cents",
    "tax_cents",
    "settlement_date",
    "kind",
]


