"""PayRail v1 client.

PayRail retires the v1 API on 2027-03-31 (legacy surcharge from that date,
full shutdown later in 2027). See BACKLOG.md item 1.
"""
from dataclasses import dataclass
from typing import Optional

import httpx

from app.config import settings


