"""Valuation summary generator (D-12 -> output/valuation_summary.xlsx).

Rule: Market cap and stock price datasets are SIMULATED and must be labeled SIMULATED.
Monetary unit: INR Crore.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from src.etl.normaliser import normalize_dataframe_ids

load_dotenv()

SIMULATED_DATA_LABEL = "SIMULATED"
DEFAULT_DB_PATH = Path(os.getenv("DATABASE_PATH", "data/nifty100.db"))
DEFAULT_OUTPUT_PATH = Path(os.getenv("OUTPUT_DIR", "output")) / "valuation_summary.xlsx"


def tag_simulated_source(metadata: dict | None = None) -> dict:
    """Attach the mandatory SIMULATED label to valuation metadata."""
    data = dict(metadata or {})
    data["data_source_label"] = SIMULATED_DATA_LABEL
    return data


def generate_valuation_summary(
    db_path: Path = DEFAULT_DB_PATH,
    output_path: Path = DEFAULT_OUTPUT_PATH,
) -> pd.DataFrame:
    """Generate valuation_summary.xlsx clearly labeled SIMULATED."""
    with sqlite3.connect(db_path) as conn:
        companies = normalize_dataframe_ids(
            pd.read_sql_query("SELECT company_id, company_name, roce_percentage, roe_percentage FROM companies", conn)
        )
        sectors = normalize_dataframe_ids(
            pd.read_sql_query("SELECT company_id, broad_sector, sub_sector, market_cap_category FROM sectors", conn)
        )
        mc = normalize_dataframe_ids(pd.read_sql_query("SELECT * FROM market_cap", conn))
        ratios = normalize_dataframe_ids(pd.read_sql_query("SELECT * FROM financial_ratios", conn))

    mc_latest = (
        mc.sort_values(["company_id", "year"])
        .drop_duplicates(subset=["company_id"], keep="last")
        .rename(columns={"year": "valuation_year"})
    )
    ratios_latest = (
        ratios.dropna(subset=["fiscal_year_num"])
        .sort_values(["company_id", "fiscal_year_num"])
        .drop_duplicates(subset=["company_id"], keep="last")
    )

    df = (
        companies.merge(sectors.drop_duplicates("company_id"), on="company_id", how="left")
        .merge(
            mc_latest[
                [
                    "company_id",
                    "valuation_year",
                    "market_cap_crore",
                    "enterprise_value_crore",
                    "pe_ratio",
                    "pb_ratio",
                    "ev_ebitda",
                    "dividend_yield_pct",
                ]
            ],
            on="company_id",
            how="left",
        )
        .merge(
            ratios_latest[["company_id", "return_on_equity_pct", "debt_to_equity", "interest_coverage"]],
            on="company_id",
            how="left",
        )
    )
    df["data_source_label"] = SIMULATED_DATA_LABEL
    df["currency_unit"] = "INR Crore"

    # Relative valuation vs sector median
    sector_med = (
        df.groupby("broad_sector")[["pe_ratio", "pb_ratio", "ev_ebitda", "dividend_yield_pct", "market_cap_crore"]]
        .median(numeric_only=True)
        .round(2)
        .reset_index()
    )
    sector_med["data_source_label"] = SIMULATED_DATA_LABEL

    df = df.merge(
        sector_med[["broad_sector", "pe_ratio", "pb_ratio"]].rename(
            columns={"pe_ratio": "sector_median_pe", "pb_ratio": "sector_median_pb"}
        ),
        on="broad_sector",
        how="left",
    )
    df["pe_vs_sector_pct"] = (
        ((df["pe_ratio"] - df["sector_median_pe"]) / df["sector_median_pe"]) * 100.0
    ).round(2)

    df["valuation_bucket"] = df["pe_vs_sector_pct"].apply(
        lambda x: (
            "Discount (<-15%)" if pd.notna(x) and x < -15
            else "Fair Value (-15% to +15%)" if pd.notna(x) and x <= 15
            else "Premium (>+15%)" if pd.notna(x)
            else "N/A"
        )
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        df.sort_values("market_cap_crore", ascending=False).to_excel(
            writer, sheet_name="Valuation (SIMULATED)", index=False
        )
        sector_med.to_excel(writer, sheet_name="Sector Medians (SIMULATED)", index=False)

    print(f"Wrote valuation summary ({len(df)} companies, labeled SIMULATED) to {output_path}.")
    return df


if __name__ == "__main__":
    generate_valuation_summary()
