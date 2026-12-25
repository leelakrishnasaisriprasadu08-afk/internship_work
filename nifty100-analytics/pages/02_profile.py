"""Screen 02: Company Profile."""

import streamlit as st

from src.dashboard.utils.db import query_df
from src.dashboard.utils.ui import inject_theme, kpi_card, page_header, section_title

inject_theme()
page_header(
    "Company Profile",
    "Deep dive into fundamentals, multi-year ratios, valuation, and rule-based pros & cons.",
    badges=[("INR CRORE", "blue"), ("0 INTEREST → DEBT FREE", "green"), ("NEG BASE CAGR → TURNAROUND", "slate")],
)

companies = query_df("SELECT company_id, company_name FROM companies ORDER BY company_id")
if companies.empty:
    st.warning("Database is empty. Run `make load` first.")
else:
    options = companies["company_id"].tolist()
    selected = st.selectbox("Select Company Ticker", options)

    profile = query_df(
        """
        SELECT c.*, s.broad_sector, s.sub_sector, s.market_cap_category
        FROM companies c
        LEFT JOIN sectors s ON s.company_id = c.company_id
        WHERE c.company_id = ?
        """,
        (selected,),
    )
    if not profile.empty:
        row = profile.iloc[0]
        section_title(f"{row['company_name']} ({selected})")
        if row.get("about_company"):
            st.caption(row.get("about_company"))

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            kpi_card("Sector", str(row.get("broad_sector") or "N/A"), str(row.get("sub_sector") or ""))
        with m2:
            kpi_card("ROCE %", f"{row.get('roce_percentage')}%", "Reported company ROCE")
        with m3:
            kpi_card("ROE %", f"{row.get('roe_percentage')}%", "Reported company ROE")
        with m4:
            kpi_card("Book Value", f"₹{row.get('book_value')}", "Per share (INR)")

    st.write("")
    tab_ratios, tab_val, tab_pc = st.tabs(["Financial Ratios", "Valuation (SIMULATED)", "Pros & Cons"])

    with tab_ratios:
        ratios = query_df(
            """
            SELECT year, net_profit_margin_pct, operating_profit_margin_pct, return_on_equity_pct,
                   debt_to_equity, interest_coverage, fcf_margin_pct, revenue_cagr_3y, profit_cagr_3y
            FROM financial_ratios
            WHERE company_id = ?
            ORDER BY fiscal_year_num DESC
            """,
            (selected,),
        )
        if not ratios.empty:
            st.dataframe(ratios, use_container_width=True, hide_index=True)
        else:
            st.info("No ratio history found for this company.")

    with tab_val:
        val = query_df(
            """
            SELECT year, market_cap_crore, enterprise_value_crore, pe_ratio, pb_ratio, ev_ebitda, dividend_yield_pct
            FROM market_cap
            WHERE company_id = ?
            ORDER BY year DESC
            """,
            (selected,),
        )
        st.caption("SIMULATED valuation dataset — for analytics prototyping only.")
        if not val.empty:
            st.dataframe(val, use_container_width=True, hide_index=True)
        else:
            st.info("No valuation rows found.")

    with tab_pc:
        pc = query_df("SELECT pros, cons FROM prosandcons WHERE company_id = ?", (selected,))
        if not pc.empty:
            st.dataframe(pc, use_container_width=True, hide_index=True)
        else:
            st.info("No source pros/cons entries in `prosandcons`. Check `output/pros_cons_generated.csv` for rule-based output.")
