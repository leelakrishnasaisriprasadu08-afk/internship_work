"""Valuation endpoints (2 endpoints). Market data is SIMULATED."""

from fastapi import APIRouter

from src.api.db import fetch_all
from src.etl.normaliser import normalize_company_id

router = APIRouter()


@router.get("")
def valuation_overview() -> dict:
    """Get portfolio-wide valuation summary (SIMULATED market data)."""
    rows = fetch_all(
        """
        SELECT m.company_id, c.company_name, m.year, m.market_cap_crore,
               m.pe_ratio, m.pb_ratio, m.ev_ebitda, m.dividend_yield_pct
        FROM market_cap m
        LEFT JOIN companies c ON c.company_id = m.company_id
        WHERE m.year = (SELECT MAX(m2.year) FROM market_cap m2 WHERE m2.company_id = m.company_id)
        ORDER BY m.market_cap_crore DESC
        """
    )
    return {"data_source_label": "SIMULATED", "unit": "INR Crore", "count": len(rows), "items": rows}


@router.get("/{company_id}")
def get_company_valuation(company_id: str) -> dict:
    """Get company valuation summary (SIMULATED market data)."""
    cid = normalize_company_id(company_id)
    rows = fetch_all(
        "SELECT * FROM market_cap WHERE company_id = ? ORDER BY year DESC",
        (cid,),
    )
    return {
        "company_id": cid,
        "data_source_label": "SIMULATED",
        "unit": "INR Crore",
        "valuation": rows,
    }
