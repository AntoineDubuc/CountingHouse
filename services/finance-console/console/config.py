import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./billing.db")
SESSION_SECRET = os.getenv("CONSOLE_SESSION_SECRET", "dev-console-secret")
SESSION_TTL_SECONDS = int(os.getenv("CONSOLE_SESSION_TTL_SECONDS", str(12 * 3600)))
PORTAL_URL = os.getenv("PORTAL_URL", "http://localhost:8001")
