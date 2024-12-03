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


@app.post("/v1/tokens")
def create_token(body: TokenIn, authorization: str = Header(default=""), payrail_version: str = Header(default="")):
    _check_headers(authorization, payrail_version)
    token = {
        "id": f"tok_v1_{secrets.token_hex(8)}",
        "brand": _brand(body.card_number),
        "last4": body.card_number[-4:],
        "exp_month": body.exp_month,
        "exp_year": body.exp_year,
        "_number": body.card_number,
    }
    _tokens[token["id"]] = token
    return {k: v for k, v in token.items() if not k.startswith("_")}


@app.post("/v1/charges")
def create_charge(
    body: ChargeIn,
    authorization: str = Header(default=""),
    payrail_version: str = Header(default=""),
    idempotency_key: str = Header(default=""),
):
    _check_headers(authorization, payrail_version)
    if idempotency_key and idempotency_key in _idempotency:
        return _idempotency[idempotency_key]
    token = _tokens.get(body.source)
    if token is None:
        return JSONResponse({"error": {"code": "invalid_source", "message": "unknown token"}}, status_code=400)
    charge_id = _charge_id()
    decline = DECLINES.get(token["_number"])
    charge = {
        "id": charge_id,
        "amount": body.amount,
        "currency": body.currency,
        "status": "failed" if decline else "succeeded",
        "failure_code": decline,
    }
    _charges[charge_id] = charge
    if decline:
        result = JSONResponse({"error": {"code": decline, "message": "card declined", "charge": charge_id}}, status_code=402)
        _idempotency[idempotency_key] = {"error": {"code": decline, "message": "card declined", "charge": charge_id}}
        return result
    if idempotency_key:
        _idempotency[idempotency_key] = charge
    return charge


@app.get("/v1/charges/{charge_id}")
def get_charge(charge_id: str, authorization: str = Header(default=""), payrail_version: str = Header(default="")):
    _check_headers(authorization, payrail_version)
    if charge_id not in _charges:
        raise HTTPException(404, "no such charge")
    return _charges[charge_id]


@app.post("/v1/refunds")
def create_refund(body: RefundIn, authorization: str = Header(default=""), payrail_version: str = Header(default="")):
    _check_headers(authorization, payrail_version)
    charge = _charges.get(body.charge)
    if charge is None or charge["status"] != "succeeded":
        return JSONResponse({"error": {"code": "charge_not_refundable", "message": "cannot refund"}}, status_code=400)
    return {"id": f"re_v1_{secrets.token_hex(4)}", "charge": body.charge, "amount": body.amount, "status": "succeeded"}
