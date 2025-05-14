"""Publishes invoice events to partner-webhooks for reseller customers."""
import logging
from typing import Optional

import httpx

from app.config import settings
from app.models import Invoice, Payment

log = logging.getLogger(__name__)


def _payment_dict(payment: Optional[Payment]) -> Optional[dict]:
    if payment is None:
        return None
    return {
        "id": payment.id,
        "amount_cents": payment.amount_cents,
        "currency": payment.currency,
        "status": payment.status,
        "attempt_number": payment.attempt_number,
        "payrail_v1_charge_id": payment.payrail_v1_charge_id,
        "payrail_v1_status": payment.payrail_v1_status,
        "failure_code": payment.failure_code,
    }


