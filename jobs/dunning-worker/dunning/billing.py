"""Talks to billing-api's internal endpoints."""
from datetime import date

import httpx

from dunning import config


def _headers() -> dict:
    return {"X-Internal-Token": config.INTERNAL_TOKEN}


def fetch_candidates() -> list[dict]:
    resp = httpx.get(f"{config.BILLING_API_URL}/internal/dunning/candidates", headers=_headers(), timeout=30)
    resp.raise_for_status()
    return resp.json()


def record_retry(invoice_id: int, status: str, charge_id: str | None, failure_code: str | None, final: bool) -> dict:
    resp = httpx.post(
        f"{config.BILLING_API_URL}/internal/invoices/{invoice_id}/retry-result",
        json={
            "payrail_v1_charge_id": charge_id or None,
            "status": status,
            "failure_code": failure_code,
            "final_attempt": final,
        },
        headers=_headers(),
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def record_reminder(invoice_id: int, next_attempt_on: date) -> None:
    resp = httpx.post(
        f"{config.BILLING_API_URL}/internal/invoices/{invoice_id}/reminder-sent",
        params={"next_attempt_on": next_attempt_on.isoformat()},
        headers=_headers(),
        timeout=30,
    )
    resp.raise_for_status()
