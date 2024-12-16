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


