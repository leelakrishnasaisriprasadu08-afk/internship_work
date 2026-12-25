"""Screener endpoints (2 endpoints)."""

from fastapi import APIRouter

from src.api.db import fetch_all
from src.screener.engine import load_screener_config

router = APIRouter()


@router.get("/strategies")
def list_strategies() -> dict:
    """List configured screener strategies from screener_config.yaml."""
    cfg = load_screener_config()
    return {
        "strategies": cfg.get("strategies", {}),
        "debt_to_equity_skip_sectors": cfg.get("exclusions", {}).get("debt_to_equity_skip_sectors", ["Financials"]),
    }


@router.post("/run")
def run_screener(payload: dict | None = None) -> dict:
    """Run stock screener (skips Financials sector on D/E filter)."""
    params = payload or {}
    min_roe = float(params.get("roe_min", 12.0))
    max_de = float(params.get("debt_to_equity_max", 1.0))
    rows = fetch_all(
        """
        SELECT c.company_id, c.company_name, fr.broad_sector, fr.year,
               fr.return_on_equity_pct, fr.operating_profit_margin_pct,
               fr.debt_to_equity, fr.interest_coverage, fr.fcf_margin_pct
        FROM companies c
        JOIN financial_ratios fr ON fr.company_id = c.company_id
        WHERE fr.fiscal_year_num = (
            SELECT MAX(fr2.fiscal_year_num) FROM financial_ratios fr2 WHERE fr2.company_id = c.company_id
        )
        AND COALESCE(fr.return_on_equity_pct, -999) >= ?
        AND (LOWER(COALESCE(fr.broad_sector, '')) = 'financials' OR COALESCE(fr.debt_to_equity, 999) <= ?)
        ORDER BY fr.return_on_equity_pct DESC
        """,
        (min_roe, max_de),
    )
    return {"count": len(rows), "skipped_de_sectors": ["Financials"], "results": rows}
