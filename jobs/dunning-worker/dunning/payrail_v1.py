"""Minimal PayRail v1 client for the dunning job.

Copied from billing-api's client in early 2025 so this job could run without
importing the API package. Only does charges.
"""
from dataclasses import dataclass
from typing import Optional

import httpx

from dunning import config

PAYRAIL_VERSION = "2019-06-01"


class PayRailError(Exception):
    def __init__(self, message: str, code: Optional[str] = None, status: Optional[int] = None):
        super().__init__(message)
        self.code = code
        self.status = status


@dataclass
class Charge:
    id: str
    status: str
    amount: int
    currency: str
    failure_code: Optional[str] = None


DECLINE_CODES = {"card_declined", "insufficient_funds", "expired_card", "do_not_honor"}


