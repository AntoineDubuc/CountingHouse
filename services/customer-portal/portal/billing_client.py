from typing import Optional

import httpx

from portal import config


class BillingError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(detail)
        self.status = status
        self.detail = detail


