"""Screen 05: Multi-Year Trends."""

import streamlit as st

from src.dashboard.utils.db import query_df
from src.dashboard.utils.ui import inject_theme, page_header, section_title

inject_theme()
page_header(
    "Multi-Year Trends",
    "Visualize historical revenue, operating profit, net profit, and simulated stock prices.",
    badges=[("INR CRORE", "blue"), ("STOCK PRICES: SIMULATED", "amber"), ("NEG BASE CAGR → TURNAROUND", "slate")],
)

companies = query_df("SELECT company_id FROM companies ORDER BY company_id")
if companies.empty:
    st.warning("Database is empty.")
else:
    selected = st.selectbox("Select Company", companies["company_id"].tolist())
    pl = query_df(
        """
        SELECT year, sales, operating_profit, net_profit
        FROM profitandloss
        WHERE company_id = ?
        ORDER BY id
        """,
        (selected,),
    )
    if not pl.empty:
        section_title(f"{selected} — Revenue & Profit Trend (INR Crore)")
        st.line_chart(pl.set_index("year")[["sales", "operating_profit", "net_profit"]], height=320)

    prices = query_df(
        "SELECT date, close_price FROM stock_prices WHERE company_id = ? ORDER BY date",
        (selected,),
    )
    if not prices.empty:
        section_title(f"{selected} — Close Price Trend (SIMULATED)")
        st.line_chart(prices.set_index("date")["close_price"], color="#C8F135", height=280)
