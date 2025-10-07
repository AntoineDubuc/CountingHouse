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


def publish_invoice_event(event_type: str, invoice: Invoice, payment: Optional[Payment] = None) -> None:
    customer = invoice.customer
    if not customer.reseller_id or not settings.partner_webhooks_url:
        return
    body = {
        "type": event_type,
        "reseller_id": customer.reseller_id,
        "invoice": {
            "id": invoice.id,
            "number": invoice.number,
            "status": invoice.status,
            "customer_id": customer.id,
            "customer_name": customer.name,
            "total_cents": invoice.total_cents,
