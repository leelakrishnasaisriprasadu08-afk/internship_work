"""Sector reports (D-17) and portfolio summary PDF (D-18) generator."""

from __future__ import annotations

import os
import re
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import pandas as pd
from dotenv import load_dotenv

from src.etl.normaliser import normalize_dataframe_ids

load_dotenv()

DEFAULT_DB_PATH = Path(os.getenv("DATABASE_PATH", "data/nifty100.db"))
DEFAULT_SECTOR_DIR = Path(os.getenv("REPORTS_DIR", "reports")) / "sector"
DEFAULT_PORTFOLIO_DIR = Path(os.getenv("REPORTS_DIR", "reports")) / "portfolio"


def _slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def generate_sector_reports(
    db_path: Path = DEFAULT_DB_PATH,
    output_dir: Path | str = DEFAULT_SECTOR_DIR,
) -> int:
    """Generate one PDF report per broad_sector plus a Portfolio Summary PDF."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        companies = normalize_dataframe_ids(
            pd.read_sql_query("SELECT company_id, company_name FROM companies", conn)
        )
        ratios = normalize_dataframe_ids(pd.read_sql_query("SELECT * FROM financial_ratios", conn))
        sectors = normalize_dataframe_ids(
            pd.read_sql_query("SELECT company_id, broad_sector, index_weight_pct FROM sectors", conn)
        )

    latest = (
        ratios.dropna(subset=["fiscal_year_num"])
        .sort_values(["company_id", "fiscal_year_num"])
        .drop_duplicates(subset=["company_id"], keep="last")
        .merge(companies, on="company_id", how="inner")
    )

    count = 0
    for sector, grp in latest.groupby("broad_sector"):
        if not sector:
            continue
        pdf_path = out_dir / f"{_slugify(str(sector))}_report.pdf"
        grp_sorted = grp.sort_values("return_on_equity_pct", ascending=False)

        with PdfPages(pdf_path) as pdf:
            fig = plt.figure(figsize=(8.27, 11.69))
            fig.text(0.06, 0.94, f"Sector Report: {sector}", fontsize=16, fontweight="bold", color="#0f172a")
            fig.text(
                0.06,
                0.913,
                f"{len(grp_sorted)} Nifty 100 Companies  |  Currency: INR Crore  |  Market data: SIMULATED",
                fontsize=9,
                color="#475569",
            )

            ax1 = fig.add_axes([0.1, 0.50, 0.82, 0.36])
            top = grp_sorted.head(15)
            ax1.barh(top["company_id"][::-1], top["return_on_equity_pct"].fillna(0)[::-1], color="#2563eb")
            ax1.set_title(f"{sector} — ROE % Comparison (Latest Year)", fontsize=11, fontweight="bold")
            ax1.set_xlabel("Return on Equity (%)")
            ax1.grid(axis="x", linestyle="--", alpha=0.4)

            ax2 = fig.add_axes([0.1, 0.10, 0.82, 0.30])
            ax2.barh(top["company_id"][::-1], top["operating_profit_margin_pct"].fillna(0)[::-1], color="#0d9488")
            ax2.set_title(f"{sector} — Operating Profit Margin %", fontsize=11, fontweight="bold")
            ax2.set_xlabel("OPM (%)")
            ax2.grid(axis="x", linestyle="--", alpha=0.4)

            pdf.savefig(fig)
            plt.close(fig)
        count += 1

    # Also generate D-18 Portfolio Summary PDF
    generate_portfolio_summary(latest, sectors, DEFAULT_PORTFOLIO_DIR / "nifty100_portfolio_summary.pdf")
    print(f"Generated {count} sector report PDFs in {out_dir}.")
    return count


def generate_portfolio_summary(
    latest_df: pd.DataFrame,
    sectors_df: pd.DataFrame,
    output_path: Path,
) -> Path:
    """Generate the Nifty 100 Portfolio Summary PDF (D-18)."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    sec_agg = (
        latest_df.groupby("broad_sector")
        .agg(
            companies=("company_id", "nunique"),
            avg_roe=("return_on_equity_pct", "mean"),
            avg_opm=("operating_profit_margin_pct", "mean"),
            total_fcf=("free_cash_flow_cr", "sum"),
        )
        .round(2)
        .sort_values("total_fcf", ascending=False)
    )

    with PdfPages(output_path) as pdf:
        fig = plt.figure(figsize=(8.27, 11.69))
        fig.text(0.06, 0.94, "Nifty 100 Portfolio Summary Report", fontsize=16, fontweight="bold", color="#0f172a")
        fig.text(
            0.06,
            0.913,
            f"Universe: {latest_df['company_id'].nunique()} Companies across {len(sec_agg)} Sectors  |  INR Crore",
            fontsize=9.5,
            color="#475569",
        )
        fig.text(
            0.06,
            0.892,
            "NOTE: stock_prices and market_cap datasets are SIMULATED.",
            fontsize=8,
            color="#b45309",
            style="italic",
        )

        ax1 = fig.add_axes([0.14, 0.50, 0.78, 0.34])
        ax1.barh(sec_agg.index[::-1], sec_agg["total_fcf"].fillna(0)[::-1], color="#16a34a")
        ax1.set_title("Total Free Cash Flow by Sector (INR Crore)", fontsize=11, fontweight="bold")
        ax1.grid(axis="x", linestyle="--", alpha=0.4)

        ax2 = fig.add_axes([0.14, 0.10, 0.78, 0.30])
        ax2.barh(sec_agg.index[::-1], sec_agg["avg_roe"].fillna(0)[::-1], color="#2563eb")
        ax2.set_title("Average ROE % by Sector (Latest Year)", fontsize=11, fontweight="bold")
        ax2.grid(axis="x", linestyle="--", alpha=0.4)

        pdf.savefig(fig)
        plt.close(fig)

    print(f"Generated portfolio summary PDF at {output_path}.")
    return output_path


if __name__ == "__main__":
    generate_sector_reports()
