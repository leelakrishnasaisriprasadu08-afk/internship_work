"""Company tearsheet PDF generator (D-16 -> reports/tearsheets/).

Generates 92 one-page PDF tearsheets using matplotlib PdfPages (zero extra dependencies).
Monetary unit: INR Crore. Simulated market datasets are clearly labeled SIMULATED.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import pandas as pd
from dotenv import load_dotenv

from src.etl.normaliser import normalize_dataframe_ids
from src.nlp.pros_cons_generator import generate_pros_cons

load_dotenv()

DEFAULT_DB_PATH = Path(os.getenv("DATABASE_PATH", "data/nifty100.db"))
DEFAULT_OUTPUT_DIR = Path(os.getenv("REPORTS_DIR", "reports")) / "tearsheets"


def generate_tearsheets(
    db_path: Path = DEFAULT_DB_PATH,
    output_dir: Path | str = DEFAULT_OUTPUT_DIR,
) -> int:
    """Generate one-page PDF tearsheets for all 92 companies."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        companies = normalize_dataframe_ids(pd.read_sql_query("SELECT * FROM companies", conn))
        sectors = normalize_dataframe_ids(pd.read_sql_query("SELECT * FROM sectors", conn))
        ratios = normalize_dataframe_ids(pd.read_sql_query("SELECT * FROM financial_ratios", conn))
        pl = normalize_dataframe_ids(pd.read_sql_query("SELECT * FROM profitandloss", conn))
        mc = normalize_dataframe_ids(pd.read_sql_query("SELECT * FROM market_cap", conn))

    sectors_map = sectors.drop_duplicates("company_id").set_index("company_id").to_dict("index")
    mc_latest = mc.sort_values(["company_id", "year"]).drop_duplicates("company_id", keep="last").set_index("company_id")

    count = 0
    for _, comp in companies.sort_values("company_id").iterrows():
        cid = comp["company_id"]
        cname = comp.get("company_name") or cid
        sec_info = sectors_map.get(cid, {})
        sector = sec_info.get("broad_sector", "N/A")
        sub_sector = sec_info.get("sub_sector", "N/A")

        comp_ratios = ratios[ratios["company_id"] == cid].sort_values("fiscal_year_num")
        latest_r = comp_ratios.iloc[-1].to_dict() if not comp_ratios.empty else {}
        pc = generate_pros_cons(latest_r)

        comp_pl = pl[pl["company_id"] == cid].tail(8)

        pdf_path = out_dir / f"{cid}_tearsheet.pdf"
        with PdfPages(pdf_path) as pdf:
            fig = plt.figure(figsize=(8.27, 11.69))  # A4 portrait
            fig.patch.set_facecolor("white")

            # Header
            fig.text(0.06, 0.94, f"{cname} ({cid})", fontsize=16, fontweight="bold", color="#0f172a")
            fig.text(
                0.06,
                0.915,
                f"Sector: {sector} | Sub-sector: {sub_sector} | Currency: INR Crore",
                fontsize=9.5,
                color="#475569",
            )
            fig.text(
                0.06,
                0.897,
                "NOTE: Market cap, P/E, P/B and stock price metrics are SIMULATED datasets.",
                fontsize=8,
                color="#b45309",
                style="italic",
            )

            # Key Metrics Box
            mcap_txt = (
                f"INR {mc_latest.loc[cid, 'market_cap_crore']:,.0f} Cr (SIM)"
                if cid in mc_latest.index and pd.notna(mc_latest.loc[cid, "market_cap_crore"])
                else "N/A"
            )
            pe_txt = (
                f"{mc_latest.loc[cid, 'pe_ratio']:.1f}x (SIM)"
                if cid in mc_latest.index and pd.notna(mc_latest.loc[cid, "pe_ratio"])
                else "N/A"
            )

            kpis = [
                ("FY", str(latest_r.get("year") or "N/A")),
                ("ROE %", f"{latest_r['return_on_equity_pct']:.1f}%" if pd.notna(latest_r.get("return_on_equity_pct")) else "N/A"),
                ("OPM %", f"{latest_r['operating_profit_margin_pct']:.1f}%" if pd.notna(latest_r.get("operating_profit_margin_pct")) else "N/A"),
                ("D/E", f"{latest_r['debt_to_equity']:.2f}" if pd.notna(latest_r.get("debt_to_equity")) else "N/A"),
                ("Int. Cov.", str(latest_r.get("interest_coverage") or "N/A")),
                ("3Y Rev CAGR", str(latest_r.get("revenue_cagr_3y") or "N/A")),
                ("Market Cap", mcap_txt),
                ("P/E Ratio", pe_txt),
            ]
            y_pos = 0.85
            for i, (label, val) in enumerate(kpis):
                x_pos = 0.06 + (i % 4) * 0.225
                if i == 4:
                    y_pos = 0.785
                fig.text(x_pos, y_pos, label, fontsize=8, color="#64748b")
                fig.text(x_pos, y_pos - 0.02, val, fontsize=10, fontweight="bold", color="#1e293b")

            # Revenue & Net Profit chart
            ax1 = fig.add_axes([0.08, 0.44, 0.84, 0.28])
            if not comp_pl.empty and "sales" in comp_pl.columns:
                xs = range(len(comp_pl))
                labels = [str(y) for y in comp_pl["year"]]
                ax1.bar([x - 0.18 for x in xs], comp_pl["sales"].fillna(0), width=0.36, label="Sales (INR Cr)", color="#2563eb")
                ax1.bar([x + 0.18 for x in xs], comp_pl["net_profit"].fillna(0), width=0.36, label="Net Profit (INR Cr)", color="#16a34a")
                ax1.set_xticks(list(xs))
                ax1.set_xticklabels(labels, rotation=30, ha="right", fontsize=8)
                ax1.set_title("Revenue & Net Profit Trend (INR Crore)", fontsize=11, fontweight="bold")
                ax1.legend(fontsize=8)
                ax1.grid(axis="y", linestyle="--", alpha=0.4)
            else:
                ax1.text(0.5, 0.5, "No P&L history available", ha="center", va="center")
                ax1.axis("off")

            # Pros & Cons
            fig.text(0.06, 0.36, "Key Strengths (Pros)", fontsize=11, fontweight="bold", color="#15803d")
            y = 0.33
            for item in pc["pros"][:5]:
                fig.text(0.07, y, f"• {item}", fontsize=9, color="#1e293b")
                y -= 0.025

            fig.text(0.06, 0.19, "Key Watchpoints (Cons)", fontsize=11, fontweight="bold", color="#b91c1c")
            y = 0.16
            for item in pc["cons"][:5]:
                fig.text(0.07, y, f"• {item}", fontsize=9, color="#1e293b")
                y -= 0.025

            fig.text(
                0.06,
                0.03,
                "Generated by Nifty 100 Analytics Platform  |  Monetary values in INR Crore",
                fontsize=7.5,
                color="#94a3b8",
            )
            pdf.savefig(fig)
            plt.close(fig)
        count += 1

    print(f"Generated {count} company tearsheet PDFs in {out_dir}.")
    return count


if __name__ == "__main__":
    generate_tearsheets()
