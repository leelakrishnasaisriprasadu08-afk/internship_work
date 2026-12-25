"""Health check endpoints (2 endpoints)."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def health_check() -> dict:
    """Service health status."""
    return {"status": "ok", "service": "nifty100-analytics"}


@router.get("/health/rules")
def active_rules() -> dict:
    """Expose key analytics rules enforced by the platform."""
    return {
        "currency_unit": "INR Crore",
        "company_id_normalization": "TRIM + UPPER",
        "financials_skip_de_filter": True,
        "negative_base_cagr_label": "TURNAROUND",
        "zero_interest_label": "Debt Free",
        "simulated_datasets": ["stock_prices", "market_cap"],
    }
