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


class PayRailV1Client:
    def __init__(self, base_url: Optional[str] = None, api_key: Optional[str] = None, timeout: float = 15.0):
        self.base_url = (base_url or settings.payrail_base_url).rstrip("/")
        self.api_key = api_key or settings.payrail_api_key
        self.timeout = timeout

    def _headers(self, idempotency_key: Optional[str] = None) -> dict:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "PayRail-Version": settings.payrail_api_version,
        }
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        return headers
