"""Portfolio endpoints (2 endpoints)."""

from fastapi import APIRouter

from src.api.db import fetch_all

router = APIRouter()


@router.get("/summary")
def portfolio_summary() -> dict:
    """Get Nifty 100 portfolio summary KPIs."""
    rows = fetch_all(
        """
        SELECT COUNT(DISTINCT company_id) AS companies,
               ROUND(AVG(return_on_equity_pct), 2) AS avg_roe_pct,
               ROUND(AVG(operating_profit_margin_pct), 2) AS avg_opm_pct,
               ROUND(SUM(free_cash_flow_cr), 2) AS total_fcf_cr
        FROM financial_ratios
        WHERE fiscal_year_num = 2024
        """
    )
    return {"unit": "INR Crore", "summary": rows[0] if rows else None}


@router.get("/clusters")
def portfolio_clusters() -> dict:
    """Get clustering labels for Nifty 100 companies."""
    rows = fetch_all("SELECT * FROM cluster_labels ORDER BY cluster_id, company_id")
    return {"count": len(rows), "clusters": rows}
