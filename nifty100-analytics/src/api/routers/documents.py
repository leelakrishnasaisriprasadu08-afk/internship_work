"""Generated documents/reports endpoint (1 endpoint)."""

from pathlib import Path
from fastapi import APIRouter

router = APIRouter()


@router.get("")
def list_documents() -> dict:
    """List generated tearsheets, sector reports, and portfolio PDFs."""
    groups = {}
    for key, rel in [
        ("tearsheets", Path("reports/tearsheets")),
        ("sector_reports", Path("reports/sector")),
        ("portfolio_reports", Path("reports/portfolio")),
        ("radar_charts", Path("reports/radar_charts")),
        ("docs", Path("docs")),
    ]:
        groups[key] = sorted(p.name for p in rel.iterdir() if p.is_file()) if rel.exists() else []
    return {
        "counts": {k: len(v) for k, v in groups.items()},
        "documents": groups,
    }
