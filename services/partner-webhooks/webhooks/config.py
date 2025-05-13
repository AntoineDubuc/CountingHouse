import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./webhooks.db")
INTERNAL_TOKEN = os.getenv("INTERNAL_TOKEN", "dev-internal-token")
DELIVERY_TIMEOUT_SECONDS = float(os.getenv("DELIVERY_TIMEOUT_SECONDS", "10"))
# Version string sent to resellers. Resellers parse payloads against this.
PAYLOAD_VERSION = "2023-02"
