"""Fake PayRail v1 API for local development and tests.

Behaves like the parts of PayRail v1 we use. Test cards:
  4242424242424242  succeeds
  4000000000000002  declined (card_declined)
  4000000000009995  declined (insufficient_funds)
"""
import secrets
from datetime import date, timedelta

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

app = FastAPI(title="payrail-stub", version="1.0")

SUPPORTED_VERSION = "2019-06-01"
DECLINES = {"4000000000000002": "card_declined", "4000000000009995": "insufficient_funds"}

_tokens: dict[str, dict] = {}
_charges: dict[str, dict] = {}
_idempotency: dict[str, dict] = {}


def _check_headers(authorization: str, version: str) -> None:
    if not authorization.startswith("Bearer sk_"):
        raise HTTPException(401, "invalid API key")
    if version != SUPPORTED_VERSION:
        raise HTTPException(400, f"unsupported PayRail-Version {version}")


def _brand(number: str) -> str:
    return {"4": "visa", "5": "mastercard", "3": "amex"}.get(number[:1], "unknown")


def _charge_id() -> str:
    # v1 ids embed the settlement date (next business day).
    settle = date.today() + timedelta(days=1)
    while settle.weekday() >= 5:
        settle += timedelta(days=1)
    return f"ch_v1_{settle:%Y%m%d}_{secrets.token_hex(4)}"


class TokenIn(BaseModel):
    card_number: str
    exp_month: int
    exp_year: int
    cvc: str


class ChargeIn(BaseModel):
    amount: int
    currency: str
    source: str
    description: str = ""


class RefundIn(BaseModel):
    charge: str
    amount: int


