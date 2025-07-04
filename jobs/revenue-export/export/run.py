"""Month-end revenue export for Finance. Scheduled by deploy/crontab at 04:00
UTC on the 1st; can be re-run for any month: python -m export.run 2026-09
"""
import logging
import sys
from datetime import date

import psycopg
from psycopg.rows import dict_row

from export import config, csvfile, sftp
from export.recognize import recognize_annual, recognize_monthly
from export.sqlfile import load_queries

log = logging.getLogger("revenue-export")


def month_bounds(arg: str | None) -> tuple[date, date]:
    if arg:
        year, month = (int(x) for x in arg.split("-"))
    else:
        today = date.today()
        year, month = (today.year, today.month - 1) if today.month > 1 else (today.year - 1, 12)
    start = date(year, month, 1)
    end = date(year + (month == 12), month % 12 + 1, 1)
    return start, end


def run(month_start: date, month_end: date) -> list:
    queries = load_queries()
    params = {"period_start": month_start, "period_end": month_end}
    with psycopg.connect(config.DATABASE_URL, row_factory=dict_row) as conn:
        paid = conn.execute(queries["paid_invoices"], params).fetchall()
        annual = conn.execute(queries["annual_invoices_in_service"], params).fetchall()
        prorations = conn.execute(queries["proration_lines"], params).fetchall()
        credits = conn.execute(queries["credit_notes"], params).fetchall()
        uncollectible = conn.execute(queries["uncollectible"], params).fetchall()

    paid_numbers = {r["invoice_number"] for r in paid}
    rows = [recognize_monthly(r) for r in paid if r["service_interval"] == "month"]
    rows += [
        recognize_annual(r, month_start, month_end, paid_this_month=r["invoice_number"] in paid_numbers)
        for r in annual
    ]
    missing_settlement = [r.invoice_number for r in rows if r.settlement_date is None]
    if missing_settlement:
        log.warning("%d rows without a settlement date: %s", len(missing_settlement), missing_settlement[:10])

    files = [csvfile.write_revenue_csv(rows, month_start, config.OUTPUT_DIR)]
    files.append(csvfile.write_simple_csv("prorations", prorations, month_start, config.OUTPUT_DIR))
    files.append(csvfile.write_simple_csv("credit_notes", credits, month_start, config.OUTPUT_DIR))
    files.append(csvfile.write_simple_csv("uncollectible", uncollectible, month_start, config.OUTPUT_DIR))
    sftp.upload(files)
    return rows


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    start, end = month_bounds(sys.argv[1] if len(sys.argv) > 1 else None)
    rows = run(start, end)
    log.info("exported %d revenue rows for %s", len(rows), start.strftime("%Y-%m"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
