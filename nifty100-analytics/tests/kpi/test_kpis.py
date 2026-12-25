"""KPI calculation unit tests covering CAGR and Interest Coverage rules."""

from src.analytics.cagr import calculate_cagr
from src.analytics.ratios import interest_coverage_ratio


def test_cagr_negative_base_returns_turnaround():
    assert calculate_cagr(-100.0, 200.0, 3) == "TURNAROUND"


def test_cagr_positive_values():
    assert calculate_cagr(100.0, 121.0, 2) == 10.0


def test_interest_coverage_zero_interest_is_debt_free():
    assert interest_coverage_ratio(500.0, 0.0) == "Debt Free"
    assert interest_coverage_ratio(500.0, 100.0) == 5.0
