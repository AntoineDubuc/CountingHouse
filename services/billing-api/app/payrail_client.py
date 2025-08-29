"""PayRail v1 client.

PayRail retires the v1 API on 2027-03-31 (legacy surcharge from that date,
full shutdown later in 2027). See BACKLOG.md item 1.
"""
from dataclasses import dataclass
from typing import Optional

import httpx

from app.config import settings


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


@dataclass
class Token:
    id: str
    brand: str
    last4: str
    exp_month: int
    exp_year: int


DECLINE_CODES = {"card_declined", "insufficient_funds", "expired_card", "do_not_honor"}


