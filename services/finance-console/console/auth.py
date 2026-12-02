"""Staff sessions for the finance console.

Sign-in is a placeholder: the "Continue with Larkfield SSO" button signs in
the demo staff member below. The session cookie is signed so it can't be
forged, the same way the customer portal signs its links.
"""
import base64
import hashlib
import hmac
import time
from typing import Optional

from console import config

COOKIE_NAME = "console_session"

STAFF = {
    "raj.p": {"username": "raj.p", "name": "Raj Patel", "title": "Finance operations"},
}
DEMO_STAFF = "raj.p"


def _mac(message: bytes) -> str:
    return hmac.new(config.SESSION_SECRET.encode(), message, hashlib.sha256).hexdigest()


def make_session(username: str, ttl: Optional[int] = None) -> str:
    expires = int(time.time()) + (ttl or config.SESSION_TTL_SECONDS)
    message = base64.urlsafe_b64encode(f"{username}:{expires}".encode())
    return f"{message.decode()}.{_mac(message)}"


def read_session(token: str) -> Optional[dict]:
    try:
        message, mac = token.rsplit(".", 1)
        if not hmac.compare_digest(_mac(message.encode()), mac):
            return None
        username, expires = base64.urlsafe_b64decode(message.encode()).decode().split(":")
    except (ValueError, UnicodeDecodeError):
        return None
    if int(expires) < time.time():
        return None
    return STAFF.get(username)
