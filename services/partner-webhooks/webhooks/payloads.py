"""Builds the payload resellers receive.

The payment block exposes PayRail v1 fields directly. Several resellers
reconcile against payrail_charge_id, so changing it is a breaking change
for them (needs notice; see docs/adr/0004).
"""
import uuid
from datetime import datetime, timezone
from typing import Optional

from webhooks import config

EVENT_TYPES = {
    "invoice.finalized",
    "invoice.paid",
    "invoice.payment_failed",
    "invoice.voided",
    "invoice.uncollectible",
}


def build_payment_block(payment: Optional[dict]) -> Optional[dict]:
    if not payment:
        return None
    return {
        "amount": payment["amount_cents"],
        "currency": payment["currency"],
        "status": payment["status"],
        "attempt": payment["attempt_number"],
        "payrail_charge_id": payment["payrail_v1_charge_id"],
        "payrail_status": payment["payrail_v1_status"],
        "failure_code": payment.get("failure_code"),
    }


