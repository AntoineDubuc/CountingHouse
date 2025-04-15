"""Talks to billing-api's internal endpoints."""
from datetime import date

import httpx

from dunning import config


def _headers() -> dict:
    return {"X-Internal-Token": config.INTERNAL_TOKEN}


