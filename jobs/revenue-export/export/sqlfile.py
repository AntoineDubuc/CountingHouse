"""Loads named queries from queries.sql (blocks starting with '-- name: x')."""
from pathlib import Path

QUERIES_PATH = Path(__file__).with_name("queries.sql")


