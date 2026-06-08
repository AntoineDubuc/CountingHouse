"""Customers sign in with a link from their invoice email.

Link token = base64(customer_id:expiry):hmac. The session cookie carries the
same token.
"""
import base64
import hashlib
import hmac
import time
from typing import Optional

from portal import config

COOKIE_NAME = "portal_session"


def _mac(message: bytes) -> str:
    return hmac.new(config.SESSION_SECRET.encode(), message, hashlib.sha256).hexdigest()


def make_token(customer_id: int, ttl: Optional[int] = None) -> str:
    expires = int(time.time()) + (ttl or config.LINK_TTL_SECONDS)
    message = base64.urlsafe_b64encode(f"{customer_id}:{expires}".encode())
    return f"{message.decode()}.{_mac(message)}"


def read_token(token: str) -> Optional[int]:
    try:
        message, mac = token.rsplit(".", 1)
    except ValueError:
        return None
    if not hmac.compare_digest(_mac(message.encode()), mac):
        return None
    customer_id, expires = base64.urlsafe_b64decode(message.encode()).decode().split(":")
    if int(expires) < time.time():
        return None
    return int(customer_id)
