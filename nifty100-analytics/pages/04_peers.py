"""Screen 04: Peer Comparison."""

from pathlib import Path
import streamlit as st

from src.dashboard.utils.db import query_df
from src.dashboard.utils.ui import inject_theme, page_header, section_title

inject_theme()
page_header(
    "Peer Comparison",
    "Benchmark any company against its broad sector median using percentile radar charts.",
    badges=[("92 RADAR CHARTS", "blue"), ("INR CRORE", "slate")],
)

companies = query_df("SELECT company_id FROM companies ORDER BY company_id")
if companies.empty:
    st.warning("Database is empty.")
else:
    selected = st.selectbox("Select Company", companies["company_id"].tolist())
    left, right = st.columns([1, 1.35])

    with left:
        section_title("Percentile Radar Chart")
        radar_path = Path("reports/radar_charts") / f"{selected}_radar.png"
        if radar_path.exists():
            st.image(str(radar_path), use_container_width=True, caption=f"{selected} vs Sector Median (Percentile)")
        else:
            st.info("Run `python -m src.analytics.peer` to generate radar charts.")

    with right:
        section_title("Sector Peer Table")
        peers = query_df(
            """
            SELECT fr.company_id, c.company_name, fr.broad_sector,
                   fr.return_on_equity_pct, fr.operating_profit_margin_pct,
                   fr.net_profit_margin_pct, fr.debt_to_equity, fr.fcf_margin_pct
            FROM financial_ratios fr
            JOIN companies c ON c.company_id = fr.company_id
            WHERE fr.broad_sector = (SELECT broad_sector FROM sectors WHERE company_id = ?)
              AND fr.fiscal_year_num = (
                  SELECT MAX(fiscal_year_num) FROM financial_ratios WHERE company_id = fr.company_id
              )
            ORDER BY fr.return_on_equity_pct DESC
            """,
            (selected,),
        )
        st.dataframe(peers, use_container_width=True, hide_index=True, height=420)
