"""Screen 03: Stock Screener."""

import streamlit as st

from src.dashboard.utils.db import query_df
from src.dashboard.utils.ui import inject_theme, kpi_card, page_header, section_title
from src.screener.engine import apply_de_filter

inject_theme()
page_header(
    "Stock Screener",
    "Filter Nifty 100 companies by profitability, operating margins, and leverage.",
    badges=[("FINANCIALS SKIPPED ON D/E", "green"), ("VALUATIONS: SIMULATED", "amber")],
)

df = query_df(
    """
    SELECT c.company_id, c.company_name, fr.broad_sector AS sector, fr.year,
           fr.return_on_equity_pct, fr.operating_profit_margin_pct,
           fr.debt_to_equity, fr.interest_coverage, fr.fcf_margin_pct
    FROM companies c
    JOIN financial_ratios fr ON fr.company_id = c.company_id
    WHERE fr.fiscal_year_num = (
        SELECT MAX(fr2.fiscal_year_num) FROM financial_ratios fr2 WHERE fr2.company_id = c.company_id
    )
    ORDER BY c.company_id
    """
)

if df.empty:
    st.warning("Run `make ratios` to populate `financial_ratios`.")
else:
    with st.container(border=True):
        c1, c2, c3 = st.columns(3)
        min_roe = c1.slider("Min ROE %", -10.0, 40.0, 12.0, 1.0)
        min_opm = c2.slider("Min OPM %", -10.0, 50.0, 10.0, 1.0)
        max_de = c3.slider("Max D/E (excl. Financials)", 0.0, 5.0, 1.0, 0.1)

    filtered = df[
        (df["return_on_equity_pct"].fillna(-1e9) >= min_roe)
        & (df["operating_profit_margin_pct"].fillna(-1e9) >= min_opm)
    ]
    filtered = apply_de_filter(filtered, max_de=max_de, skip_sectors={"Financials"})

    k1, k2, k3 = st.columns(3)
    with k1:
        kpi_card("Matched Companies", str(len(filtered)), f"Out of {len(df)} screened")
    with k2:
        fin_cnt = int((filtered["sector"].str.lower() == "financials").sum())
        kpi_card("Financials Included", str(fin_cnt), "Exempt from D/E filter rule")
    with k3:
        avg_roe = filtered["return_on_equity_pct"].mean() if not filtered.empty else 0.0
        kpi_card("Avg ROE %", f"{avg_roe:.1f}%", "Across matched basket")

    section_title("Screened Results")
    st.dataframe(filtered, use_container_width=True, hide_index=True)
