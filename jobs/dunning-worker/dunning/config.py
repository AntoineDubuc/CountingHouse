import os

BILLING_API_URL = os.getenv("BILLING_API_URL", "http://localhost:8000")
INTERNAL_TOKEN = os.getenv("INTERNAL_TOKEN", "dev-internal-token")
PAYRAIL_BASE_URL = os.getenv("PAYRAIL_BASE_URL", "http://localhost:8090")
PAYRAIL_API_KEY = os.getenv("PAYRAIL_API_KEY", "sk_test_local")
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
MAIL_FROM = os.getenv("MAIL_FROM", "billing@example.com")
PORTAL_URL = os.getenv("PORTAL_URL", "http://localhost:8001")
DRY_RUN = os.getenv("DUNNING_DRY_RUN", "0") == "1"
