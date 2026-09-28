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

    def _post(self, path: str, body: dict, idempotency_key: Optional[str] = None) -> dict:
        try:
            resp = httpx.post(
                f"{self.base_url}{path}",
                json=body,
                headers=self._headers(idempotency_key),
                timeout=self.timeout,
            )
        except httpx.HTTPError as exc:
            raise PayRailError(f"PayRail unreachable: {exc}") from exc
        if resp.status_code >= 500:
            raise PayRailError("PayRail server error", status=resp.status_code)
        data = resp.json()
        if resp.status_code >= 400 and data.get("error", {}).get("code") not in DECLINE_CODES:
            err = data.get("error", {})
            raise PayRailError(err.get("message", "PayRail request failed"), err.get("code"), resp.status_code)
        return data

    def create_token(self, card_number: str, exp_month: int, exp_year: int, cvc: str) -> Token:
        data = self._post(
            "/v1/tokens",
            {"card_number": card_number, "exp_month": exp_month, "exp_year": exp_year, "cvc": cvc},
        )
        return Token(data["id"], data["brand"], data["last4"], data["exp_month"], data["exp_year"])

    def create_charge(self, token: str, amount_cents: int, currency: str, idempotency_key: str, description: str = "") -> Charge:
        data = self._post(
            "/v1/charges",
            {"amount": amount_cents, "currency": currency, "source": token, "description": description},
            idempotency_key=idempotency_key,
        )
        if "error" in data:
            return Charge(
                id=data["error"].get("charge", ""),
                status="failed",
                amount=amount_cents,
                currency=currency,
                failure_code=data["error"]["code"],
            )
        return Charge(data["id"], data["status"], data["amount"], data["currency"], data.get("failure_code"))

    def refund(self, charge_id: str, amount_cents: int) -> dict:
        return self._post("/v1/refunds", {"charge": charge_id, "amount": amount_cents})

    def get_charge(self, charge_id: str) -> Charge:
        try:
            resp = httpx.get(f"{self.base_url}/v1/charges/{charge_id}", headers=self._headers(), timeout=self.timeout)
        except httpx.HTTPError as exc:
            raise PayRailError(f"PayRail unreachable: {exc}") from exc
        if resp.status_code != 200:
            raise PayRailError("charge lookup failed", status=resp.status_code)
        data = resp.json()
        return Charge(data["id"], data["status"], data["amount"], data["currency"], data.get("failure_code"))


def get_payrail() -> PayRailV1Client:
    return PayRailV1Client()
