"""Cash flow intelligence KPIs and Excel deliverable (D-13 -> output/cashflow_intelligence.xlsx).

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
DEFAULT_OUTPUT_PATH = Path(os.getenv("OUTPUT_DIR", "output")) / "cashflow_intelligence.xlsx"


def free_cash_flow(cash_from_operations: float | None, capex: float | None) -> float | None:
    """Compute Free Cash Flow (INR Crore)."""
    if cash_from_operations is None or capex is None:
        return None
    return round(cash_from_operations - abs(capex), 2)


def fcf_margin(fcf: float | None, revenue: float | None) -> float | None:
    """Compute Free Cash Flow margin (%)."""
    if fcf is None or revenue is None or revenue == 0:
        return None
    return round((fcf / revenue) * 100.0, 2)


def generate_cashflow_intelligence(
    db_path: Path = DEFAULT_DB_PATH,
    output_path: Path = DEFAULT_OUTPUT_PATH,
) -> pd.DataFrame:
    """Generate multi-sheet cashflow_intelligence.xlsx."""
    with sqlite3.connect(db_path) as conn:
        ratios = normalize_dataframe_ids(pd.read_sql_query("SELECT * FROM financial_ratios", conn))
        pl = normalize_dataframe_ids(
            pd.read_sql_query("SELECT company_id, year, sales, net_profit FROM profitandloss", conn)
        )
        companies = normalize_dataframe_ids(
            pd.read_sql_query("SELECT company_id, company_name FROM companies", conn)
        )

    df = ratios.merge(companies, on="company_id", how="left").merge(
        pl.drop_duplicates(subset=["company_id", "year"], keep="last"),
        on=["company_id", "year"],
        how="left",
    )

    df["cash_conversion_ratio"] = [
        safe_divide(ocf, np_, 1.0) if (pd.notna(np_) and float(np_) > 0) else None
        for ocf, np_ in zip(df["cash_from_operations_cr"], df["net_profit"])
    ]
    df["fcf_quality_flag"] = df.apply(
        lambda r: (
            "Strong Cash Generator"
            if pd.notna(r["free_cash_flow_cr"]) and r["free_cash_flow_cr"] > 0 and pd.notna(r["fcf_margin_pct"]) and r["fcf_margin_pct"] >= 10
            else "Positive FCF"
            if pd.notna(r["free_cash_flow_cr"]) and r["free_cash_flow_cr"] > 0
            else "Negative FCF"
            if pd.notna(r["free_cash_flow_cr"])
            else "N/A"
        ),
        axis=1,
    )

    latest = (
        df.dropna(subset=["fiscal_year_num"])
        .sort_values(["company_id", "fiscal_year_num"])
        .drop_duplicates(subset=["company_id"], keep="last")
    )

    sector_summary = (
        latest.groupby("broad_sector")
        .agg(
            companies=("company_id", "nunique"),
            total_ocf_cr=("cash_from_operations_cr", "sum"),
            total_capex_cr=("capex_cr", "sum"),
            total_fcf_cr=("free_cash_flow_cr", "sum"),
            median_fcf_margin_pct=("fcf_margin_pct", "median"),
            median_cash_conversion=("cash_conversion_ratio", "median"),
        )
        .round(2)
        .reset_index()
    )

    detail_cols = [
        "company_id",
        "company_name",
        "broad_sector",
        "year",
        "fiscal_year_num",
        "sales",
        "net_profit",
        "cash_from_operations_cr",
        "capex_cr",
        "free_cash_flow_cr",
        "fcf_margin_pct",
        "cash_conversion_ratio",
        "fcf_quality_flag",
    ]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        latest[detail_cols].sort_values("free_cash_flow_cr", ascending=False).to_excel(
            writer, sheet_name="Latest Summary", index=False
        )
        sector_summary.sort_values("total_fcf_cr", ascending=False).to_excel(
            writer, sheet_name="Sector Cashflow", index=False
        )
        df[detail_cols].sort_values(["company_id", "fiscal_year_num"], na_position="last").to_excel(
            writer, sheet_name="Historical", index=False
        )

    print(f"Wrote cashflow intelligence ({len(df):,} historical rows, {len(latest)} latest) to {output_path}.")
    return df


if __name__ == "__main__":
    generate_cashflow_intelligence()
