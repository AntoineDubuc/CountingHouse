"""Publishes invoice events to partner-webhooks for reseller customers."""
import logging
from typing import Optional

import httpx

from app.config import settings
from app.models import Invoice, Payment

log = logging.getLogger(__name__)


