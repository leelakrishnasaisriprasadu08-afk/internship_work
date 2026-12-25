"""Screen 06: Sector Intelligence."""

import streamlit as st

from src.dashboard.utils.db import query_df
from src.dashboard.utils.ui import inject_theme, kpi_card, page_header, section_title

inject_theme()
page_header(
    "Sector Intelligence",
    "Cross-sector profitability, margins, and free cash flow comparisons for FY2024.",
    badges=[("INR CRORE", "blue"), ("10 BROAD SECTORS", "slate")],
)

df = query_df(
    """
    SELECT broad_sector,
           COUNT(DISTINCT company_id) AS companies,
           ROUND(AVG(return_on_equity_pct), 2) AS avg_roe_pct,
           ROUND(AVG(operating_profit_margin_pct), 2) AS avg_opm_pct,
           ROUND(AVG(net_profit_margin_pct), 2) AS avg_npm_pct,
           ROUND(AVG(fcf_margin_pct), 2) AS avg_fcf_margin_pct
    FROM financial_ratios
    WHERE fiscal_year_num = 2024
    GROUP BY broad_sector
    ORDER BY avg_roe_pct DESC
    """
)
if df.empty:
    st.warning("Run `make ratios` first.")
else:
    c1, c2, c3 = st.columns(3)
    with c1:
        kpi_card("Top ROE Sector", str(df.iloc[0]["broad_sector"]), f"{df.iloc[0]['avg_roe_pct']}% avg ROE")
    with c2:
        top_opm = df.sort_values("avg_opm_pct", ascending=False).iloc[0]
        kpi_card("Top Margin Sector", str(top_opm["broad_sector"]), f"{top_opm['avg_opm_pct']}% avg OPM")
    with c3:
        kpi_card("Sectors Tracked", str(len(df)), "Latest fiscal year 2024")

    section_title("Sector Averages — Profitability & Margins")
    st.dataframe(df, use_container_width=True, hide_index=True)

    section_title("Sector Comparison Chart")
    st.bar_chart(df.set_index("broad_sector")[["avg_roe_pct", "avg_opm_pct", "avg_npm_pct"]], height=340)
