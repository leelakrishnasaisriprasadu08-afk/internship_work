"""Financial ratio computation and population for financial_ratios table (D-05).

Rules:
- All monetary values are in INR Crore.
- Always normalize company_id (TRIM + UPPER) before joins.
- If Interest Expense = 0, display 'Debt Free' instead of dividing by zero.
- If CAGR has a negative base year, return 'TURNAROUND' instead of calculating CAGR.
"""

from __future__ import annotations

import os
import re
import sqlite3
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from src.analytics.cagr import calculate_cagr
from src.etl.normaliser import normalize_dataframe_ids

load_dotenv()

DEFAULT_DB_PATH = Path(os.getenv("DATABASE_PATH", "data/nifty100.db"))
_YEAR_RE = re.compile(r"(19\d{2}|20\d{2})")
_SHORT_YEAR_RE = re.compile(r"-(\d{2})$")


def extract_fiscal_year(value: object) -> int | None:
    """Extract a 4-digit fiscal year from strings like 'Mar 2024', 'Mar-22', or '2024'."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip()
    if text.upper() == "TTM":
        return None
    m = _YEAR_RE.search(text)
    if m:
        return int(m.group(1))
    m_short = _SHORT_YEAR_RE.search(text)
    if m_short:
        yy = int(m_short.group(1))
        return 2000 + yy if yy <= 50 else 1900 + yy
    return None


def interest_coverage_ratio(ebit: float | None, interest_expense: float | None) -> float | str | None:
    """Compute Interest Coverage Ratio, returning 'Debt Free' when interest_expense == 0."""
    if interest_expense is None or pd.isna(interest_expense):
        return None
    if float(interest_expense) == 0.0:
        return "Debt Free"
    if ebit is None or pd.isna(ebit):
        return None
    return round(float(ebit) / float(interest_expense), 2)


def safe_divide(numerator: float | None, denominator: float | None, multiplier: float = 1.0) -> float | None:
    """Safely divide two numbers, returning None on missing or zero denominator."""
    if numerator is None or denominator is None or pd.isna(numerator) or pd.isna(denominator):
        return None
    denom = float(denominator)
    if denom == 0.0:
        return None
    return round((float(numerator) / denom) * multiplier, 2)


def _compute_3y_cagr_series(df: pd.DataFrame, value_col: str) -> list[object]:
    """Compute 3-year CAGR per company_id using fiscal_year_num."""
    results: list[object] = [None] * len(df)
    for _, grp in df.groupby("company_id", sort=False):
        yr_map: dict[int, float] = {}
        for idx, row in grp.iterrows():
            fy = row["fiscal_year_num"]
            val = row[value_col]
            if pd.notna(fy) and pd.notna(val):
                yr_map[int(fy)] = float(val)
        for idx, row in grp.iterrows():
            fy = row["fiscal_year_num"]
            if pd.isna(fy):
                continue
            fy_int = int(fy)
            end_val = yr_map.get(fy_int)
            base_val = yr_map.get(fy_int - 3)
            if base_val is not None and end_val is not None:
                results[idx] = calculate_cagr(base_val, end_val, 3)
    return results


def build_financial_ratios(conn: sqlite3.Connection) -> pd.DataFrame:
    """Build enriched financial_ratios DataFrame from core P&L, BS, CF, and sectors tables."""
    pl = normalize_dataframe_ids(pd.read_sql_query("SELECT * FROM profitandloss", conn))
    bs = normalize_dataframe_ids(pd.read_sql_query("SELECT * FROM balancesheet", conn))
    cf = normalize_dataframe_ids(pd.read_sql_query("SELECT * FROM cashflow", conn))
    sectors = normalize_dataframe_ids(pd.read_sql_query("SELECT company_id, broad_sector FROM sectors", conn))

    pl["fiscal_year_num"] = pl["year"].apply(extract_fiscal_year)
    bs["fiscal_year_num"] = bs["year"].apply(extract_fiscal_year)
    cf["fiscal_year_num"] = cf["year"].apply(extract_fiscal_year)

    # Deduplicate per (company_id, fiscal_year_num) keeping the last reported entry.
    bs_clean = bs.dropna(subset=["fiscal_year_num"]).sort_values(["company_id", "fiscal_year_num"]).drop_duplicates(
        subset=["company_id", "fiscal_year_num"], keep="last"
    )
    cf_clean = cf.dropna(subset=["fiscal_year_num"]).sort_values(["company_id", "fiscal_year_num"]).drop_duplicates(
        subset=["company_id", "fiscal_year_num"], keep="last"
    )
    pl_clean = pl.sort_values(["company_id", "fiscal_year_num"], na_position="last")

    merged = pl_clean.merge(
        bs_clean[
            ["company_id", "fiscal_year_num", "equity_capital", "reserves", "borrowings", "total_assets"]
        ],
        on=["company_id", "fiscal_year_num"],
        how="left",
    ).merge(
        cf_clean[
            ["company_id", "fiscal_year_num", "operating_activity", "investing_activity", "financing_activity"]
        ],
        on=["company_id", "fiscal_year_num"],
        how="left",
    ).merge(
        sectors.drop_duplicates(subset=["company_id"]),
        on="company_id",
        how="left",
    )

    merged["equity_total"] = merged["equity_capital"].fillna(0) + merged["reserves"].fillna(0)
    merged["ebit"] = merged["operating_profit"] - merged["depreciation"].fillna(0)

    out = pd.DataFrame(
        {
            "company_id": merged["company_id"],
            "broad_sector": merged["broad_sector"],
            "year": merged["year"],
            "fiscal_year_num": merged["fiscal_year_num"].astype("Int64"),
            "net_profit_margin_pct": [safe_divide(n, s, 100.0) for n, s in zip(merged["net_profit"], merged["sales"])],
            "operating_profit_margin_pct": merged["opm_percentage"],
            "return_on_equity_pct": [
                safe_divide(n, e, 100.0) for n, e in zip(merged["net_profit"], merged["equity_total"])
            ],
            "debt_to_equity": [safe_divide(b, e, 1.0) for b, e in zip(merged["borrowings"], merged["equity_total"])],
            "interest_coverage": [
                str(v) if v is not None else None
                for v in (
                    interest_coverage_ratio(eb, intr) for eb, intr in zip(merged["ebit"], merged["interest"])
                )
            ],
            "asset_turnover": [safe_divide(s, a, 1.0) for s, a in zip(merged["sales"], merged["total_assets"])],
            "free_cash_flow_cr": [
                round(float(ocf) + float(inv), 2) if pd.notna(ocf) and pd.notna(inv) else None
                for ocf, inv in zip(merged["operating_activity"], merged["investing_activity"])
            ],
            "capex_cr": [
                round(abs(float(inv)), 2) if pd.notna(inv) and float(inv) < 0 else 0.0 if pd.notna(inv) else None
                for inv in merged["investing_activity"]
            ],
            "earnings_per_share": merged["eps"],
            "dividend_payout_ratio_pct": merged["dividend_payout"],
            "total_debt_cr": merged["borrowings"],
            "cash_from_operations_cr": merged["operating_activity"],
            "sales": merged["sales"],
            "net_profit": merged["net_profit"],
        }
    ).reset_index(drop=True)

    out["revenue_cagr_3y"] = [str(v) if v is not None else None for v in _compute_3y_cagr_series(out, "sales")]
    out["profit_cagr_3y"] = [str(v) if v is not None else None for v in _compute_3y_cagr_series(out, "net_profit")]
    out["fcf_margin_pct"] = [safe_divide(f, s, 100.0) for f, s in zip(out["free_cash_flow_cr"], out["sales"])]

    # Drop helper raw columns so financial_ratios stays focused on ratios & KPIs.
    return out.drop(columns=["sales", "net_profit"])


def populate_financial_ratios(db_path: Path = DEFAULT_DB_PATH) -> pd.DataFrame:
    """Compute and persist the enriched financial_ratios table in nifty100.db."""
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found at {db_path}. Run `make load` first.")

    with sqlite3.connect(db_path) as conn:
        ratios_df = build_financial_ratios(conn)
        ratios_df.to_sql("financial_ratios", conn, if_exists="replace", index=False)

    debt_free_cnt = (ratios_df["interest_coverage"] == "Debt Free").sum()
    turnaround_cnt = (
        (ratios_df["revenue_cagr_3y"] == "TURNAROUND").sum()
        + (ratios_df["profit_cagr_3y"] == "TURNAROUND").sum()
    )
    print(
        f"Populated financial_ratios with {len(ratios_df):,} rows "
        f"({ratios_df['company_id'].nunique()} companies). "
        f"'Debt Free' rows: {debt_free_cnt} | 'TURNAROUND' CAGR tags: {turnaround_cnt}."
    )
    return ratios_df


if __name__ == "__main__":
    populate_financial_ratios()
