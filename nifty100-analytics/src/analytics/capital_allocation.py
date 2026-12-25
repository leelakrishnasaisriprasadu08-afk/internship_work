"""Capital allocation analysis generator (D-06 -> output/capital_allocation.csv).

Monetary unit: INR Crore.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from src.analytics.ratios import safe_divide
from src.etl.normaliser import normalize_dataframe_ids

load_dotenv()

DEFAULT_DB_PATH = Path(os.getenv("DATABASE_PATH", "data/nifty100.db"))
DEFAULT_OUTPUT_PATH = Path(os.getenv("OUTPUT_DIR", "output")) / "capital_allocation.csv"


def generate_capital_allocation(
    db_path: Path = DEFAULT_DB_PATH,
    output_path: Path = DEFAULT_OUTPUT_PATH,
) -> pd.DataFrame:
    """Aggregate capital allocation metrics per company and fiscal year."""
    with sqlite3.connect(db_path) as conn:
        ratios = normalize_dataframe_ids(pd.read_sql_query("SELECT * FROM financial_ratios", conn))
        companies = normalize_dataframe_ids(
            pd.read_sql_query("SELECT company_id, company_name FROM companies", conn)
        )
        cf = normalize_dataframe_ids(
            pd.read_sql_query(
                "SELECT company_id, year, operating_activity, investing_activity, financing_activity, net_cash_flow FROM cashflow",
                conn,
            )
        )

    df = ratios.merge(companies, on="company_id", how="left").merge(
        cf.drop_duplicates(subset=["company_id", "year"], keep="last"),
        on=["company_id", "year"],
        how="left",
    )

    df["reinvestment_rate_pct"] = [
        safe_divide(capex, ocf, 100.0) if (pd.notna(ocf) and float(ocf) > 0) else None
        for capex, ocf in zip(df["capex_cr"], df["cash_from_operations_cr"])
    ]
    df["capital_efficiency_bucket"] = df["return_on_equity_pct"].apply(
        lambda r: (
            "High (>20%)" if pd.notna(r) and r > 20
            else "Healthy (12-20%)" if pd.notna(r) and r >= 12
            else "Moderate (0-12%)" if pd.notna(r) and r >= 0
            else "Negative" if pd.notna(r)
            else "N/A"
        )
    )

    cols = [
        "company_id",
        "company_name",
        "broad_sector",
        "year",
        "fiscal_year_num",
        "cash_from_operations_cr",
        "investing_activity",
        "financing_activity",
        "net_cash_flow",
        "capex_cr",
        "free_cash_flow_cr",
        "fcf_margin_pct",
        "reinvestment_rate_pct",
        "dividend_payout_ratio_pct",
        "return_on_equity_pct",
        "debt_to_equity",
        "interest_coverage",
        "total_debt_cr",
        "capital_efficiency_bucket",
    ]
    out = df[cols].sort_values(["company_id", "fiscal_year_num"], na_position="last").reset_index(drop=True)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(output_path, index=False)
    print(f"Wrote {len(out):,} rows to {output_path}.")
    return out


if __name__ == "__main__":
    generate_capital_allocation()
