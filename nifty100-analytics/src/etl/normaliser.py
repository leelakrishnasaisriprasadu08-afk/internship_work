"""Normalization helpers for Nifty 100 ETL.

Rules:
- Always normalize company_id (trim whitespace and convert to uppercase) before joins.
- All monetary values are stored in INR Crore.
"""

from __future__ import annotations

import pandas as pd


def normalize_company_id(value: str | None) -> str:
    """Trim surrounding spaces and convert a company_id to uppercase."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    return str(value).strip().upper()


def normalize_dataframe_ids(df: pd.DataFrame, column: str = "company_id") -> pd.DataFrame:
    """Return a copy of df with normalized company_id values."""
    out = df.copy()
    if column in out.columns:
        out[column] = out[column].apply(normalize_company_id)
    return out


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize column names to snake_case."""
    out = df.copy()
    out.columns = [
        str(col).strip().lower().replace(" ", "_").replace("-", "_")
        for col in out.columns
    ]
    return out
