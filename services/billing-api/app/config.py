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


def load_settings() -> Settings:
    return Settings(
        database_url=os.getenv("DATABASE_URL", "sqlite:///./billing.db"),
        payrail_base_url=os.getenv("PAYRAIL_BASE_URL", "http://localhost:8090"),
        payrail_api_key=os.getenv("PAYRAIL_API_KEY", "sk_test_local"),
        # Pinned when we integrated in 2022. v1 only accepts 2019-06-01.
        payrail_api_version=os.getenv("PAYRAIL_API_VERSION", "2019-06-01"),
        partner_webhooks_url=os.getenv("PARTNER_WEBHOOKS_URL", ""),
        internal_token=os.getenv("INTERNAL_TOKEN", "dev-internal-token"),
        default_currency=os.getenv("DEFAULT_CURRENCY", "usd"),
        invoice_due_days=int(os.getenv("INVOICE_DUE_DAYS", "14")),
    )


settings = load_settings()
