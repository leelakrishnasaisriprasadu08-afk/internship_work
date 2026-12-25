"""Config-driven stock screener engine (D-07, D-08).

Rules:
- Skip the Financials sector while applying the D/E (debt_to_equity) screener filter.
- Label simulated datasets (market_cap valuations) as SIMULATED.
- All monetary values are in INR Crore.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import pandas as pd
import yaml
from dotenv import load_dotenv

from src.etl.normaliser import normalize_dataframe_ids

load_dotenv()

DEFAULT_DB_PATH = Path(os.getenv("DATABASE_PATH", "data/nifty100.db"))
DEFAULT_CONFIG_PATH = Path(os.getenv("SCREENER_CONFIG_PATH", "config/screener_config.yaml"))
DEFAULT_OUTPUT_PATH = Path(os.getenv("OUTPUT_DIR", "output")) / "screener_output.xlsx"


def load_screener_config(config_path: Path | str = DEFAULT_CONFIG_PATH) -> dict:
    """Load screener configuration from YAML."""
    with Path(config_path).open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def apply_de_filter(
    df: pd.DataFrame,
    max_de: float,
    skip_sectors: set[str] | None = None,
    sector_col: str = "sector",
    de_col: str = "debt_to_equity",
) -> pd.DataFrame:
    """Apply Debt-to-Equity filter while skipping Financials sector rows."""
    skip_sectors = {s.strip().lower() for s in (skip_sectors or {"Financials"})}
    if sector_col not in df.columns or de_col not in df.columns:
        return df.copy()

    is_skipped_sector = df[sector_col].fillna("").astype(str).str.strip().str.lower().isin(skip_sectors)
    passes_de = df[de_col].notna() & (df[de_col] <= max_de)
    return df[is_skipped_sector | passes_de].copy()


def _load_latest_universe(db_path: Path = DEFAULT_DB_PATH) -> pd.DataFrame:
    """Build latest-year screening universe joined with companies, sectors, and SIMULATED market_cap."""
    with sqlite3.connect(db_path) as conn:
        companies = normalize_dataframe_ids(
            pd.read_sql_query("SELECT company_id, company_name, roce_percentage FROM companies", conn)
        )
        ratios = normalize_dataframe_ids(pd.read_sql_query("SELECT * FROM financial_ratios", conn))
        mc = normalize_dataframe_ids(pd.read_sql_query("SELECT * FROM market_cap", conn))

    ratios_latest = (
        ratios.dropna(subset=["fiscal_year_num"])
        .sort_values(["company_id", "fiscal_year_num"])
        .drop_duplicates(subset=["company_id"], keep="last")
    )
    mc_latest = (
        mc.sort_values(["company_id", "year"])
        .drop_duplicates(subset=["company_id"], keep="last")
        .rename(columns={"year": "valuation_year"})
    )

    df = companies.merge(ratios_latest, on="company_id", how="left").merge(
        mc_latest[["company_id", "valuation_year", "market_cap_crore", "pe_ratio", "pb_ratio", "ev_ebitda"]],
        on="company_id",
        how="left",
    )
    df["sector"] = df["broad_sector"]
    df["market_data_label"] = "SIMULATED"
    return df


def _apply_strategy(df: pd.DataFrame, filters: dict, skip_sectors: set[str]) -> pd.DataFrame:
    out = df.copy()

    if "roe_min" in filters and "return_on_equity_pct" in out.columns:
        out = out[out["return_on_equity_pct"].fillna(-1e9) >= filters["roe_min"]]
    if "roce_min" in filters and "roce_percentage" in out.columns:
        out = out[out["roce_percentage"].fillna(-1e9) >= filters["roce_min"]]
    if "opm_min" in filters and "operating_profit_margin_pct" in out.columns:
        out = out[out["operating_profit_margin_pct"].fillna(-1e9) >= filters["opm_min"]]
    if "fcf_margin_min" in filters and "fcf_margin_pct" in out.columns:
        out = out[out["fcf_margin_pct"].fillna(-1e9) >= filters["fcf_margin_min"]]
    if "cash_from_operations_min" in filters and "cash_from_operations_cr" in out.columns:
        out = out[out["cash_from_operations_cr"].fillna(-1e9) >= filters["cash_from_operations_min"]]
    if "pe_ratio_max" in filters and "pe_ratio" in out.columns:
        out = out[out["pe_ratio"].notna() & (out["pe_ratio"] <= filters["pe_ratio_max"])]
    if "pb_ratio_max" in filters and "pb_ratio" in out.columns:
        out = out[out["pb_ratio"].notna() & (out["pb_ratio"] <= filters["pb_ratio_max"])]
    if "debt_to_equity_max" in filters:
        out = apply_de_filter(out, max_de=filters["debt_to_equity_max"], skip_sectors=skip_sectors)
    if "interest_coverage_eq" in filters and "interest_coverage" in out.columns:
        out = out[out["interest_coverage"] == filters["interest_coverage_eq"]]

    return out.sort_values("company_id").reset_index(drop=True)


def run_screener(
    db_path: Path = DEFAULT_DB_PATH,
    config_path: Path = DEFAULT_CONFIG_PATH,
    output_path: Path = DEFAULT_OUTPUT_PATH,
) -> dict[str, pd.DataFrame]:
    """Run all strategies in screener_config.yaml and save screener_output.xlsx."""
    cfg = load_screener_config(config_path)
    skip_sectors = set(cfg.get("exclusions", {}).get("debt_to_equity_skip_sectors", ["Financials"]))
    universe = _load_latest_universe(db_path)

    strategies = cfg.get("strategies", {})
    results: dict[str, pd.DataFrame] = {}
    summary_rows: list[dict] = []

    display_cols = [
        "company_id",
        "company_name",
        "broad_sector",
        "year",
        "return_on_equity_pct",
        "roce_percentage",
        "operating_profit_margin_pct",
        "net_profit_margin_pct",
        "debt_to_equity",
        "interest_coverage",
        "fcf_margin_pct",
        "cash_from_operations_cr",
        "pe_ratio",
        "pb_ratio",
        "market_data_label",
    ]
    available_cols = [c for c in display_cols if c in universe.columns]

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        for name, spec in strategies.items():
            matched = _apply_strategy(universe, spec.get("filters", {}), skip_sectors)
            results[name] = matched[available_cols]
            summary_rows.append(
                {
                    "strategy": name,
                    "description": spec.get("description", ""),
                    "matches": len(matched),
                    "financials_de_skipped": True,
                    "uses_simulated_market_data": bool(spec.get("simulated_data_warning", False)),
                }
            )
            sheet_name = name[:31]
            results[name].to_excel(writer, sheet_name=sheet_name, index=False)

        pd.DataFrame(summary_rows).to_excel(writer, sheet_name="Summary", index=False)

    print(f"Wrote screener output to {output_path}:")
    for row in summary_rows:
        print(f"  - {row['strategy']}: {row['matches']} companies")
    return results


if __name__ == "__main__":
    run_screener()
