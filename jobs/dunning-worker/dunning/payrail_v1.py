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


class PayRailV1Client:
    def __init__(self, base_url: Optional[str] = None, api_key: Optional[str] = None, timeout: float = 15.0):
        self.base_url = (base_url or config.PAYRAIL_BASE_URL).rstrip("/")
        self.api_key = api_key or config.PAYRAIL_API_KEY
        self.timeout = timeout

    def _headers(self, idempotency_key: Optional[str] = None) -> dict:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "PayRail-Version": PAYRAIL_VERSION,
        }
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        return headers
