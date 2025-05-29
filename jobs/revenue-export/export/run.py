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


