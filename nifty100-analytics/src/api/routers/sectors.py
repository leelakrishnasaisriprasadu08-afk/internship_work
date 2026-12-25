"""Sector endpoints (2 endpoints)."""

from fastapi import APIRouter

from src.api.db import fetch_all

router = APIRouter()


@router.get("")
def list_sectors() -> dict:
    """List available sectors with company counts."""
    rows = fetch_all(
        """
        SELECT broad_sector, COUNT(*) AS companies, ROUND(SUM(index_weight_pct), 2) AS total_index_weight_pct
        FROM sectors
        GROUP BY broad_sector
        ORDER BY companies DESC
        """
    )
    return {"count": len(rows), "sectors": rows}


@router.get("/{sector_name}")
def get_sector_summary(sector_name: str) -> dict:
    """Get sector-level aggregates (INR Crore)."""
    rows = fetch_all(
        """
        SELECT fr.broad_sector,
               COUNT(DISTINCT fr.company_id) AS companies,
               ROUND(AVG(fr.return_on_equity_pct), 2) AS avg_roe_pct,
               ROUND(AVG(fr.operating_profit_margin_pct), 2) AS avg_opm_pct,
               ROUND(AVG(fr.net_profit_margin_pct), 2) AS avg_npm_pct,
               ROUND(SUM(fr.free_cash_flow_cr), 2) AS total_fcf_cr
        FROM financial_ratios fr
        WHERE LOWER(fr.broad_sector) = LOWER(?)
          AND fr.fiscal_year_num = (
              SELECT MAX(fr2.fiscal_year_num) FROM financial_ratios fr2 WHERE fr2.company_id = fr.company_id
          )
        GROUP BY fr.broad_sector
        """,
        (sector_name,),
    )
    return {"sector": sector_name, "unit": "INR Crore", "summary": rows[0] if rows else None}
