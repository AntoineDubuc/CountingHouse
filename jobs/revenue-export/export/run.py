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


