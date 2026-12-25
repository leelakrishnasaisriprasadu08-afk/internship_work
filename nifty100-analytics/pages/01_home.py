"""Screen 01: Home overview."""

import streamlit as st

from src.dashboard.utils.db import query_df
from src.dashboard.utils.ui import inject_theme, kpi_card, page_header, section_title

inject_theme()
page_header(
    "Home — Nifty 100 Overview",
    "Sector composition, index weight distribution, and top revenue leaders for FY2024.",
    badges=[("INR CRORE", "blue"), ("VALUATIONS: SIMULATED", "amber")],
)

sector_df = query_df(
    """
    SELECT broad_sector, COUNT(*) AS companies, ROUND(SUM(index_weight_pct), 2) AS index_weight_pct
    FROM sectors
    GROUP BY broad_sector
    ORDER BY companies DESC
    """
)

if sector_df.empty:
    st.warning("No data found. Run `make load` and `make ratios` first.")
else:
    c1, c2, c3 = st.columns(3)
    with c1:
        kpi_card("Sectors Covered", str(len(sector_df)), "Broad GICS-style sectors")
    with c2:
        kpi_card("Total Constituents", str(int(sector_df["companies"].sum())), "Loaded from sectors.xlsx")
    with c3:
        kpi_card("Largest Sector", str(sector_df.iloc[0]["broad_sector"]), f"{int(sector_df.iloc[0]['companies'])} companies")

    st.write("")
    left, right = st.columns([1.05, 1.2])
    with left:
        section_title("Sector Composition Table")
        st.dataframe(sector_df, use_container_width=True, hide_index=True, height=340)
    with right:
        section_title("Companies per Sector")
        st.bar_chart(sector_df.set_index("broad_sector")["companies"], color="#C8F135", height=340)

top_sales = query_df(
    """
    SELECT c.company_id, c.company_name, s.broad_sector, p.year, p.sales, p.net_profit, p.opm_percentage
    FROM profitandloss p
    JOIN companies c ON c.company_id = p.company_id
    LEFT JOIN sectors s ON s.company_id = c.company_id
    WHERE p.year LIKE '%2024%'
    ORDER BY p.sales DESC
    LIMIT 10
    """
)
if not top_sales.empty:
    section_title("Top 10 Companies by Sales — 2024 (INR Crore)")
    st.dataframe(top_sales, use_container_width=True, hide_index=True)
