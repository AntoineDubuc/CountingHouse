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


