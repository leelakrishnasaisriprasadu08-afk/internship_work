"""Database connection utilities for the Streamlit dashboard."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

load_dotenv()

DEFAULT_DB_PATH = Path(os.getenv("DATABASE_PATH", "data/nifty100.db"))


def get_connection(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open a SQLite connection to nifty100.db."""
    return sqlite3.connect(db_path)


def query_df(sql: str, params: tuple | None = None, db_path: Path = DEFAULT_DB_PATH) -> pd.DataFrame:
    """Execute a read-only SQL query and return a DataFrame."""
    if not db_path.exists():
        return pd.DataFrame()
    with get_connection(db_path) as conn:
        return pd.read_sql_query(sql, conn, params=params or ())
