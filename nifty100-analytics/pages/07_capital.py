"""Screen 07: Capital Allocation."""

import streamlit as st

from src.dashboard.utils.db import query_df
from src.dashboard.utils.ui import inject_theme, kpi_card, page_header, section_title

inject_theme()
page_header(
    "Capital Allocation",
    "Operating cash flow, capex intensity, free cash flow leaders, and leverage quality.",
    badges=[("INR CRORE", "blue"), ("0 INTEREST → DEBT FREE", "green")],
)

df = query_df(
    """
    SELECT company_id, broad_sector, year, cash_from_operations_cr, capex_cr,
           free_cash_flow_cr, fcf_margin_pct, dividend_payout_ratio_pct,
           debt_to_equity, interest_coverage
    FROM financial_ratios
    WHERE fiscal_year_num = 2024
    ORDER BY free_cash_flow_cr DESC
    LIMIT 30
    """
)
if df.empty:
    st.warning("Run `make ratios` first.")
else:
    c1, c2, c3 = st.columns(3)
    with c1:
        kpi_card("Top 30 Total FCF", f"₹{df['free_cash_flow_cr'].sum():,.0f} Cr", "FY2024 cumulative")
    with c2:
        kpi_card("Total Capex", f"₹{df['capex_cr'].sum():,.0f} Cr", "Reinvestment deployed")
    with c3:
        kpi_card("Median FCF Margin", f"{df['fcf_margin_pct'].median():.1f}%", "Cash conversion strength")

    section_title("Top 30 Companies by Free Cash Flow — 2024 (INR Crore)")
    st.dataframe(df, use_container_width=True, hide_index=True)
