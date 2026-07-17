import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str
    payrail_base_url: str
    payrail_api_key: str
    payrail_api_version: str
    partner_webhooks_url: str
    internal_token: str
    default_currency: str
    invoice_due_days: int


