"""NLP parser for company analysis text (D-15 -> output/analysis_parsed.csv)."""

from __future__ import annotations

import os
import re
import sqlite3
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from src.etl.normaliser import normalize_dataframe_ids

load_dotenv()

DEFAULT_DB_PATH = Path(os.getenv("DATABASE_PATH", "data/nifty100.db"))
DEFAULT_OUTPUT_PATH = Path(os.getenv("OUTPUT_DIR", "output")) / "analysis_parsed.csv"

_PCT_RE = re.compile(r"(-?\d+(?:\.\d+)?)\s*%")


def parse_analysis_text(raw_text: str | None) -> dict:
    """Parse raw analysis text like '10 Years: 21%' into label and numeric percentage."""
    text = (raw_text or "").strip()
    if not text:
        return {"raw_text": "", "period": None, "value_pct": None}
    period = text.split(":")[0].strip() if ":" in text else None
    match = _PCT_RE.search(text)
    value_pct = float(match.group(1)) if match else None
    return {"raw_text": text, "period": period, "value_pct": value_pct}


def generate_analysis_parsed(
    db_path: Path = DEFAULT_DB_PATH,
    output_path: Path = DEFAULT_OUTPUT_PATH,
) -> pd.DataFrame:
    """Parse all rows from the analysis table and save output/analysis_parsed.csv."""
    with sqlite3.connect(db_path) as conn:
        df = normalize_dataframe_ids(pd.read_sql_query("SELECT * FROM analysis", conn))

    rows: list[dict] = []
    for _, row in df.iterrows():
        sales_g = parse_analysis_text(row.get("compounded_sales_growth"))
        profit_g = parse_analysis_text(row.get("compounded_profit_growth"))
        price_g = parse_analysis_text(row.get("stock_price_cagr"))
        roe_p = parse_analysis_text(row.get("roe"))
        rows.append(
            {
                "id": row.get("id"),
                "company_id": row.get("company_id"),
                "sales_growth_period": sales_g["period"],
                "sales_growth_pct": sales_g["value_pct"],
                "profit_growth_period": profit_g["period"],
                "profit_growth_pct": profit_g["value_pct"],
                "stock_price_cagr_period": price_g["period"],
                "stock_price_cagr_pct": price_g["value_pct"],
                "roe_period": roe_p["period"],
                "roe_pct": roe_p["value_pct"],
            }
        )

    out = pd.DataFrame(rows)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(output_path, index=False)
    print(f"Wrote {len(out)} parsed analysis rows to {output_path}.")
    return out


if __name__ == "__main__":
    generate_analysis_parsed()
