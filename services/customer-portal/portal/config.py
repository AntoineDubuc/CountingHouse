import os

BILLING_API_URL = os.getenv("BILLING_API_URL", "http://localhost:8000")
SESSION_SECRET = os.getenv("PORTAL_SESSION_SECRET", "dev-portal-secret")
LINK_TTL_SECONDS = int(os.getenv("PORTAL_LINK_TTL_SECONDS", str(7 * 24 * 3600)))
SUPPORT_EMAIL = os.getenv("SUPPORT_EMAIL", "billing@example.com")
