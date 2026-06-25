"""Delivers payloads to reseller endpoints.

One attempt per event. Failed deliveries are recorded but not retried
(see BACKLOG.md item 9).
"""
import json
import logging
from datetime import datetime

import httpx
from sqlalchemy.orm import Session

from webhooks import config
from webhooks.models import Delivery, ResellerEndpoint
from webhooks.signing import sign

log = logging.getLogger(__name__)


def deliver(session: Session, reseller: ResellerEndpoint, event_type: str, payload: dict) -> Delivery:
    body = json.dumps(payload, separators=(",", ":")).encode()
    delivery = Delivery(
        reseller_id=reseller.id,
        event_type=event_type,
        event_id=payload["id"],
        payload=body.decode(),
    )
    session.add(delivery)
    if not reseller.webhook_url or not reseller.webhook_secret:
        delivery.status = "failed"
        delivery.error = "reseller has no webhook endpoint configured"
        return delivery
    try:
        resp = httpx.post(
            reseller.webhook_url,
            content=body,
            headers={"Content-Type": "application/json", "X-Signature": sign(reseller.webhook_secret, body)},
            timeout=config.DELIVERY_TIMEOUT_SECONDS,
        )
        delivery.response_code = resp.status_code
        delivery.status = "delivered" if resp.is_success else "failed"
        if resp.is_success:
            delivery.delivered_at = datetime.utcnow()
    except httpx.HTTPError as exc:
        delivery.status = "failed"
        delivery.error = str(exc)
        log.warning("delivery to reseller %s failed: %s", reseller.id, exc)
    return delivery
