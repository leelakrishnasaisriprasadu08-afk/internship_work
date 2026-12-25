"""Shared SQLite read helper for FastAPI routers."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

DEFAULT_DB_PATH = Path(os.getenv("DATABASE_PATH", "data/nifty100.db"))


def fetch_all(sql: str, params: tuple = (), db_path: Path = DEFAULT_DB_PATH) -> list[dict]:
    """Execute a read-only query and return rows as a list of dicts."""
    if not db_path.exists():
        return []
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]
