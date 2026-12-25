"""Peer comparison endpoints (2 endpoints)."""

from fastapi import APIRouter

from src.api.db import fetch_all
from src.etl.normaliser import normalize_company_id

router = APIRouter()


@router.get("/{company_id}")
def get_peers(company_id: str) -> dict:
    """Get sector peers for a company."""
    cid = normalize_company_id(company_id)
    rows = fetch_all(
        """
        SELECT fr.company_id, c.company_name, fr.broad_sector,
               fr.return_on_equity_pct, fr.operating_profit_margin_pct,
               fr.net_profit_margin_pct, fr.debt_to_equity, fr.fcf_margin_pct
        FROM financial_ratios fr
        JOIN companies c ON c.company_id = fr.company_id
        WHERE fr.broad_sector = (SELECT broad_sector FROM sectors WHERE company_id = ?)
          AND fr.fiscal_year_num = (
              SELECT MAX(fr2.fiscal_year_num) FROM financial_ratios fr2 WHERE fr2.company_id = fr.company_id
          )
        ORDER BY fr.return_on_equity_pct DESC
        """,
        (cid,),
    )
    return {"company_id": cid, "count": len(rows), "peers": rows}


@router.get("/{company_id}/radar")
def get_peer_radar(company_id: str) -> dict:
    """Get radar chart metrics comparing company against peers."""
    cid = normalize_company_id(company_id)
    rows = fetch_all(
        """
        SELECT return_on_equity_pct, operating_profit_margin_pct,
               net_profit_margin_pct, asset_turnover, fcf_margin_pct
        FROM financial_ratios
        WHERE company_id = ?
        ORDER BY fiscal_year_num DESC
        LIMIT 1
        """,
        (cid,),
    )
    return {"company_id": cid, "radar_metrics": rows[0] if rows else {}}
