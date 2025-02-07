"""Uploads export files to the accounting system's SFTP drop."""
import logging
from pathlib import Path

from export import config

log = logging.getLogger(__name__)


