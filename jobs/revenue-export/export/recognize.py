"""Revenue recognition rules for the month-end export.

Monthly invoices: recognized in the month paid.
Annual invoices: recognized evenly across the service period (by day).
Settlement date comes from the PayRail v1 charge id, which embeds it:
    ch_v1_<YYYYMMDD>_<hex>
"""
from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional


