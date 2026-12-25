"""Data quality validator for Nifty 100 ETL.

Produces output/validation_failures.csv (D-03).
"""

from __future__ import annotations

from pathlib import Path
import pandas as pd


def validate_dataframe(
    df: pd.DataFrame,
    table_name: str,
    required_columns: list[str] | None = None,
) -> pd.DataFrame:
    """Run basic validation checks and return a DataFrame of failures."""
    failures: list[dict] = []
    required_columns = required_columns or ["company_id"]

    for col in required_columns:
        if col not in df.columns:
            failures.append(
                {
                    "table": table_name,
                    "row_index": None,
                    "column": col,
                    "rule": "required_column_missing",
                    "value": None,
                }
            )
            continue

        null_mask = df[col].isna() | (df[col].astype(str).str.strip() == "")
        for idx in df.index[null_mask]:
            failures.append(
                {
                    "table": table_name,
                    "row_index": int(idx),
                    "column": col,
                    "rule": "null_or_empty_required_value",
                    "value": df.at[idx, col],
                }
            )

    return pd.DataFrame(failures)


def write_validation_failures(failures: pd.DataFrame, output_path: Path | str = "output/validation_failures.csv") -> Path:
    """Write validation failures to CSV."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    failures.to_csv(path, index=False)
    return path
