"""Loads named queries from queries.sql (blocks starting with '-- name: x')."""
from pathlib import Path

QUERIES_PATH = Path(__file__).with_name("queries.sql")


def load_queries(path: Path = QUERIES_PATH) -> dict[str, str]:
    queries: dict[str, str] = {}
    name = None
    lines: list[str] = []
    for line in path.read_text().splitlines():
        if line.startswith("-- name:"):
            if name:
                queries[name] = "\n".join(lines).strip()
            name = line.split(":", 1)[1].strip()
            lines = []
        elif name:
            lines.append(line)
    if name:
        queries[name] = "\n".join(lines).strip()
    return queries
