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


def write_revenue_csv(rows: list[RevenueRow], month: date, output_dir: str) -> Path:
    path = Path(output_dir) / f"revenue_{month:%Y_%m}.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(COLUMNS)
        for row in rows:
            writer.writerow(
                [
                    row.invoice_number,
                    row.customer_id,
                    row.currency,
                    row.recognized_cents,
                    row.deferred_cents,
                    row.tax_cents,
                    row.settlement_date.isoformat() if row.settlement_date else "",
                    row.kind,
                ]
            )
    return path


def write_simple_csv(name: str, rows: list[dict], month: date, output_dir: str) -> Path:
    path = Path(output_dir) / f"{name}_{month:%Y_%m}.csv"
    with path.open("w", newline="") as fh:
        if not rows:
            fh.write("")
            return path
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return path
