import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://billing:billing@localhost:5432/billing")
OUTPUT_DIR = os.getenv("EXPORT_OUTPUT_DIR", "/var/exports")
SFTP_HOST = os.getenv("ACCOUNTING_SFTP_HOST", "")
SFTP_PORT = int(os.getenv("ACCOUNTING_SFTP_PORT", "22"))
SFTP_USER = os.getenv("ACCOUNTING_SFTP_USER", "")
SFTP_KEY_PATH = os.getenv("ACCOUNTING_SFTP_KEY_PATH", "/run/secrets/accounting_sftp_key")
SFTP_REMOTE_DIR = os.getenv("ACCOUNTING_SFTP_DIR", "/inbound/revenue")
