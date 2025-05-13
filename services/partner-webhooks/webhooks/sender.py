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


