"""Rule-based pros & cons generator (D-14 -> output/pros_cons_generated.csv)."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from src.etl.normaliser import normalize_dataframe_ids

load_dotenv()

DEFAULT_DB_PATH = Path(os.getenv("DATABASE_PATH", "data/nifty100.db"))
DEFAULT_OUTPUT_PATH = Path(os.getenv("OUTPUT_DIR", "output")) / "pros_cons_generated.csv"


def generate_pros_cons(metrics: dict) -> dict[str, list[str]]:
    """Generate rule-based pros and cons from normalized financial metrics."""
    pros: list[str] = []
    cons: list[str] = []

    sector = str(metrics.get("broad_sector") or "").strip().lower()
    is_financials = sector == "financials"

    if metrics.get("interest_coverage") == "Debt Free":
        pros.append("Company is virtually debt free (zero interest expense).")

    roe = metrics.get("return_on_equity_pct", metrics.get("roe"))
    if pd.notna(roe):
        if float(roe) >= 15.0:
            pros.append(f"Strong return on equity ({float(roe):.1f}%).")
        elif float(roe) < 8.0:
            cons.append(f"Low return on equity ({float(roe):.1f}%).")

    opm = metrics.get("operating_profit_margin_pct")
    if pd.notna(opm):
        if float(opm) >= 20.0:
            pros.append(f"Healthy operating profit margin ({float(opm):.1f}%).")
        elif float(opm) < 8.0:
            cons.append(f"Thin operating profit margin ({float(opm):.1f}%).")

    if not is_financials:
        de = metrics.get("debt_to_equity")
        if pd.notna(de):
            if float(de) <= 0.25:
                pros.append(f"Low leverage with Debt/Equity of {float(de):.2f}.")
            elif float(de) > 1.5:
                cons.append(f"Elevated leverage with Debt/Equity of {float(de):.2f}.")

    fcf = metrics.get("free_cash_flow_cr")
    if pd.notna(fcf):
        if float(fcf) > 0:
            pros.append(f"Positive free cash flow (INR {float(fcf):,.1f} Cr).")
        else:
            cons.append(f"Negative free cash flow (INR {float(fcf):,.1f} Cr).")

    rev_cagr = metrics.get("revenue_cagr_3y")
    if rev_cagr == "TURNAROUND":
        pros.append("Revenue turnaround from a negative base year.")
    elif rev_cagr is not None and str(rev_cagr) not in ("", "None"):
        try:
            val = float(rev_cagr)
            if val >= 15.0:
                pros.append(f"Strong 3Y revenue CAGR ({val:.1f}%).")
            elif val < 0:
                cons.append(f"Declining 3Y revenue CAGR ({val:.1f}%).")
        except ValueError:
            pass

    if not pros:
        pros.append("Stable large-cap Nifty 100 constituent.")
    if not cons:
        cons.append("No major fundamental red flags triggered.")

    return {"pros": pros, "cons": cons}


def generate_pros_cons_csv(
    db_path: Path = DEFAULT_DB_PATH,
    output_path: Path = DEFAULT_OUTPUT_PATH,
) -> pd.DataFrame:
    """Generate pros_cons_generated.csv for all 92 companies."""
    with sqlite3.connect(db_path) as conn:
        companies = normalize_dataframe_ids(
            pd.read_sql_query("SELECT company_id, company_name FROM companies", conn)
        )
        ratios = normalize_dataframe_ids(pd.read_sql_query("SELECT * FROM financial_ratios", conn))

    latest = (
        ratios.dropna(subset=["fiscal_year_num"])
        .sort_values(["company_id", "fiscal_year_num"])
        .drop_duplicates(subset=["company_id"], keep="last")
    )
    merged = companies.merge(latest, on="company_id", how="left")

    rows: list[dict] = []
    for _, row in merged.iterrows():
        pc = generate_pros_cons(row.to_dict())
        rows.append(
            {
                "company_id": row["company_id"],
                "company_name": row["company_name"],
                "broad_sector": row.get("broad_sector"),
                "year": row.get("year"),
                "pros": " | ".join(pc["pros"]),
                "cons": " | ".join(pc["cons"]),
                "pros_count": len(pc["pros"]),
                "cons_count": len(pc["cons"]),
            }
        )

    out = pd.DataFrame(rows).sort_values("company_id").reset_index(drop=True)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(output_path, index=False)
    print(f"Wrote {len(out)} generated pros/cons rows to {output_path}.")
    return out


if __name__ == "__main__":
    generate_pros_cons_csv()
