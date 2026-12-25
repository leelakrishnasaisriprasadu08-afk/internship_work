"""Main entrypoint for the Nifty 100 Analytics Streamlit Dashboard (D-11)."""

from __future__ import annotations

from pathlib import Path
import streamlit as st

from src.dashboard.utils.db import query_df
from src.dashboard.utils.ui import inject_theme, kpi_card, page_header, section_title

st.set_page_config(
    page_title="Nifty 100 Analytics",
    page_icon=":material/analytics:",
    layout="wide",
    initial_sidebar_state="expanded",
)

PAGES_DIR = Path(__file__).resolve().parents[2] / "pages"


def overview_page() -> None:
    inject_theme()
    page_header(
        "Nifty 100 Analytics",
        "Executive workspace for financials, screening, peer benchmarking, clustering, and automated reporting.",
        badges=[
            ("INR CRORE", "blue"),
            ("PRICES & MARKET CAP: SIMULATED", "amber"),
            ("12 DB TABLES LIVE", "green"),
            ("23/23 DELIVERABLES", "slate"),
        ],
    )

    companies = query_df("SELECT COUNT(*) AS cnt FROM companies")
    pl_rows = query_df("SELECT COUNT(*) AS cnt FROM profitandloss")
    ratio_rows = query_df("SELECT COUNT(*) AS cnt FROM financial_ratios")
    price_rows = query_df("SELECT COUNT(*) AS cnt FROM stock_prices")

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card("Companies", f"{int(companies['cnt'].iloc[0]) if not companies.empty else 0}", "Active universe in companies table")
    with c2:
        kpi_card("P&L Records", f"{int(pl_rows['cnt'].iloc[0]):,}" if not pl_rows.empty else "0", "Multi-year core financial statements")
    with c3:
        kpi_card("Ratio Records", f"{int(ratio_rows['cnt'].iloc[0]):,}" if not ratio_rows.empty else "0", "Includes Debt Free & TURNAROUND flags")
    with c4:
        kpi_card("Price Rows", f"{int(price_rows['cnt'].iloc[0]):,}" if not price_rows.empty else "0", "SIMULATED historical market feed")

    st.write("")
    left, right = st.columns([1.35, 1])

    with left:
        section_title("Sector Breakdown — Index Weight & Count")
        sec_df = query_df(
            """
            SELECT broad_sector, COUNT(*) AS companies, ROUND(SUM(index_weight_pct), 2) AS weight_pct
            FROM sectors
            GROUP BY broad_sector
            ORDER BY companies DESC
            """
        )
        if not sec_df.empty:
            st.bar_chart(sec_df.set_index("broad_sector")["companies"], color="#C8F135", height=290)

    with right:
        section_title("Cluster Distribution")
        cl_df = query_df(
            """
            SELECT cluster_label, COUNT(*) AS companies
            FROM cluster_labels
            GROUP BY cluster_label
            ORDER BY companies DESC
            """
        )
        if not cl_df.empty:
            st.dataframe(cl_df, use_container_width=True, hide_index=True, height=180)
        section_title("Active Platform Rules")
        st.markdown(
            "- `company_id` normalized via `TRIM + UPPER`\n"
            "- **Financials** skipped on D/E screener filter\n"
            "- Negative base-year CAGR → `TURNAROUND`\n"
            "- Zero interest expense → `Debt Free`"
        )

    section_title("Top 10 Companies by 2024 Sales (INR Crore)")
    top_df = query_df(
        """
        SELECT c.company_id, c.company_name, s.broad_sector, p.year,
               p.sales, p.net_profit, p.opm_percentage
        FROM profitandloss p
        JOIN companies c ON c.company_id = p.company_id
        LEFT JOIN sectors s ON s.company_id = c.company_id
        WHERE p.year LIKE '%2024%'
        ORDER BY p.sales DESC
        LIMIT 10
        """
    )
    if not top_df.empty:
        st.dataframe(top_df, use_container_width=True, hide_index=True)


pg = st.navigation(
    [
        st.Page(overview_page, title="Overview", icon=":material/dashboard:", default=True),
        st.Page(str(PAGES_DIR / "01_home.py"), title="01 Home", icon=":material/home:"),
        st.Page(str(PAGES_DIR / "02_profile.py"), title="02 Company Profile", icon=":material/apartment:"),
        st.Page(str(PAGES_DIR / "03_screener.py"), title="03 Screener", icon=":material/filter_alt:"),
        st.Page(str(PAGES_DIR / "04_peers.py"), title="04 Peers", icon=":material/hub:"),
        st.Page(str(PAGES_DIR / "05_trends.py"), title="05 Trends", icon=":material/trending_up:"),
        st.Page(str(PAGES_DIR / "06_sectors.py"), title="06 Sectors", icon=":material/pie_chart:"),
        st.Page(str(PAGES_DIR / "07_capital.py"), title="07 Capital Allocation", icon=":material/account_balance_wallet:"),
        st.Page(str(PAGES_DIR / "08_reports.py"), title="08 Reports", icon=":material/description:"),
    ]
)
pg.run()
