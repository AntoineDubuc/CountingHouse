"""Uploads export files to the accounting system's SFTP drop."""
import logging
from pathlib import Path

from export import config

log = logging.getLogger(__name__)


def upload(paths: list[Path]) -> None:
    if not config.SFTP_HOST:
        log.info("ACCOUNTING_SFTP_HOST not set; leaving files in %s", config.OUTPUT_DIR)
        return
    import paramiko  # only needed in production

    key = paramiko.Ed25519Key.from_private_key_file(config.SFTP_KEY_PATH)
    transport = paramiko.Transport((config.SFTP_HOST, config.SFTP_PORT))
    try:
        transport.connect(username=config.SFTP_USER, pkey=key)
        sftp = paramiko.SFTPClient.from_transport(transport)
        for path in paths:
            remote = f"{config.SFTP_REMOTE_DIR}/{path.name}"
            sftp.put(str(path), remote)
            log.info("uploaded %s", remote)
    finally:
        transport.close()
