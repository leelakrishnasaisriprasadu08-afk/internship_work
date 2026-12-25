"""ETL loader for Nifty 100 Excel files into SQLite (data/nifty100.db).

Rules:
- Use pd.read_excel(path, header=1) for all 7 core Excel files (banner in row 0).
- Use pd.read_excel(path, header=0) for the 5 supplementary/simulated Excel files.
- Always normalize company_id (trim spaces, uppercase) before joins/inserts.
- All monetary values are stored in INR Crore.
- Clearly tag simulated datasets (stock_prices, market_cap) with is_simulated=1.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from src.etl.normaliser import normalize_columns, normalize_dataframe_ids
from src.etl.validator import validate_dataframe, write_validation_failures

load_dotenv()

DEFAULT_DB_PATH = Path(os.getenv("DATABASE_PATH", "data/nifty100.db"))
SCHEMA_PATH = Path("db/schema.sql")
RAW_DATA_DIR = Path(os.getenv("RAW_DATA_DIR", "../Production_Database"))

# (filename suffix, target table, header row index, required columns, is_simulated)
TABLE_SPECS: list[tuple[str, str, int, list[str], bool]] = [
    ("companies.xlsx", "companies", 1, ["company_id", "company_name"], False),
    ("sectors.xlsx", "sectors", 0, ["company_id", "broad_sector"], False),
    ("peer_groups.xlsx", "peer_groups", 0, ["peer_group_name", "company_id"], False),
    ("profitandloss.xlsx", "profitandloss", 1, ["company_id", "year"], False),
    ("balancesheet.xlsx", "balancesheet", 1, ["company_id", "year"], False),
    ("cashflow.xlsx", "cashflow", 1, ["company_id", "year"], False),
    ("analysis.xlsx", "analysis", 1, ["company_id"], False),
    ("prosandcons.xlsx", "prosandcons", 1, ["company_id"], False),
    ("documents.xlsx", "documents", 1, ["company_id"], False),
    ("financial_ratios.xlsx", "financial_ratios", 0, ["company_id", "year"], False),
    ("market_cap.xlsx", "market_cap", 0, ["company_id", "year"], True),
    ("stock_prices.xlsx", "stock_prices", 0, ["company_id", "date"], True),
]


def init_database(db_path: Path = DEFAULT_DB_PATH, schema_path: Path = SCHEMA_PATH) -> None:
    """Initialize SQLite database tables from schema.sql."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    schema_sql = schema_path.read_text(encoding="utf-8")
    with sqlite3.connect(db_path) as conn:
        conn.executescript(schema_sql)


def read_core_excel(path: Path | str, header: int = 1) -> pd.DataFrame:
    """Read a Nifty 100 Excel file (header=1 for core files, header=0 for supplementary)."""
    df = pd.read_excel(path, header=header)
    df = normalize_columns(df)
    return df


def find_file_by_suffix(raw_dir: Path, suffix: str) -> Path | None:
    """Match Excel files that may carry timestamp/UUID prefixes."""
    matches = sorted(raw_dir.glob(f"*{suffix}"))
    return matches[0] if matches else None


def run_load(raw_dir: Path = RAW_DATA_DIR, db_path: Path = DEFAULT_DB_PATH) -> None:
    """Initialize the DB, load all 12 Excel files, and emit audit + validation CSVs."""
    init_database(db_path=db_path)

    if not raw_dir.exists():
        print(
            f"RAW_DATA_DIR not found: {raw_dir}. "
            "Set RAW_DATA_DIR in .env to point to Production_Database."
        )
        return

    audit_rows: list[dict] = []
    all_failures: list[pd.DataFrame] = []

    with sqlite3.connect(db_path) as conn:
        for suffix, table_name, header_row, req_cols, is_sim in TABLE_SPECS:
            xlsx = find_file_by_suffix(raw_dir, suffix)
            if xlsx is None:
                audit_rows.append(
                    {
                        "table": table_name,
                        "file": f"*{suffix}",
                        "header_row": header_row,
                        "rows_read": 0,
                        "rows_loaded": 0,
                        "columns": 0,
                        "validation_failures": 0,
                        "is_simulated": is_sim,
                        "status": "MISSING",
                    }
                )
                continue

            df = read_core_excel(xlsx, header=header_row)

            # In companies.xlsx, the ticker is stored in `id`.
            if table_name == "companies" and "id" in df.columns and "company_id" not in df.columns:
                df = df.rename(columns={"id": "company_id"})

            df = normalize_dataframe_ids(df, column="company_id")

            # Format date column cleanly as ISO string for stock_prices.
            if table_name == "stock_prices" and "date" in df.columns:
                df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.strftime("%Y-%m-%d")

            if is_sim:
                df["is_simulated"] = 1

            failures = validate_dataframe(df, table_name=table_name, required_columns=req_cols)
            if not failures.empty:
                all_failures.append(failures)

            # Ensure idempotency: replace table contents cleanly on each load.
            df.to_sql(table_name, conn, if_exists="replace", index=False)

            audit_rows.append(
                {
                    "table": table_name,
                    "file": xlsx.name,
                    "header_row": header_row,
                    "rows_read": len(df),
                    "rows_loaded": len(df),
                    "columns": len(df.columns),
                    "validation_failures": len(failures),
                    "is_simulated": is_sim,
                    "status": "OK",
                }
            )

    output_dir = Path(os.getenv("OUTPUT_DIR", "output"))
    output_dir.mkdir(parents=True, exist_ok=True)
    audit_path = output_dir / "load_audit.csv"
    pd.DataFrame(audit_rows).to_csv(audit_path, index=False)

    combined_failures = pd.concat(all_failures, ignore_index=True) if all_failures else pd.DataFrame(
        columns=["table", "row_index", "column", "rule", "value"]
    )
    failures_path = write_validation_failures(combined_failures, output_dir / "validation_failures.csv")

    print(f"Loaded {sum(1 for r in audit_rows if r['status'] == 'OK')}/{len(TABLE_SPECS)} tables into {db_path}.")
    print(f"Audit written to: {audit_path}")
    print(f"Validation failures ({len(combined_failures)}) written to: {failures_path}")


if __name__ == "__main__":
    run_load()
