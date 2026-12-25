"""Company endpoints (3 endpoints)."""

from fastapi import APIRouter, HTTPException

from src.api.db import fetch_all
from src.etl.normaliser import normalize_company_id

router = APIRouter()


@router.get("")
def list_companies() -> dict:
    """List Nifty 100 companies with sector metadata."""
    rows = fetch_all(
        """
        SELECT c.company_id, c.company_name, s.broad_sector, s.sub_sector,
               c.roce_percentage, c.roe_percentage, c.book_value
        FROM companies c
        LEFT JOIN sectors s ON s.company_id = c.company_id
        ORDER BY c.company_id
        """
    )
    return {"count": len(rows), "unit": "INR Crore", "items": rows}


@router.get("/{company_id}")
def get_company(company_id: str) -> dict:
    """Get normalized company profile."""
    cid = normalize_company_id(company_id)
    rows = fetch_all(
        """
        SELECT c.*, s.broad_sector, s.sub_sector, s.index_weight_pct, s.market_cap_category
        FROM companies c
        LEFT JOIN sectors s ON s.company_id = c.company_id
        WHERE c.company_id = ?
        """,
        (cid,),
    )
    if not rows:
        raise HTTPException(status_code=404, detail=f"Company '{cid}' not found.")
    return {"company_id": cid, "unit": "INR Crore", "data": rows[0]}


@router.get("/{company_id}/ratios")
def get_company_ratios(company_id: str) -> dict:
    """Get computed financial ratios for a company."""
    cid = normalize_company_id(company_id)
    rows = fetch_all(
        """
        SELECT * FROM financial_ratios
        WHERE company_id = ?
        ORDER BY fiscal_year_num DESC
        """,
        (cid,),
    )
    return {"company_id": cid, "count": len(rows), "unit": "INR Crore", "ratios": rows}
