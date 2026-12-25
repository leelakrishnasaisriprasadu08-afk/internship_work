"""CAGR calculations for Nifty 100 analytics.

Rule: If CAGR has a negative base year, return 'TURNAROUND' instead of calculating CAGR.
"""

from __future__ import annotations


def calculate_cagr(begin_value: float | None, end_value: float | None, years: int) -> float | str | None:
    """Compute Compound Annual Growth Rate (percentage).

    Returns:
        - 'TURNAROUND' if begin_value < 0.
        - None if inputs are missing, years <= 0, begin_value == 0, or end_value < 0.
        - Percentage value rounded to 2 decimal places otherwise.
    """
    if begin_value is None or end_value is None or years <= 0:
        return None
    if begin_value < 0:
        return "TURNAROUND"
    if begin_value == 0 or end_value < 0:
        return None

    cagr = ((end_value / begin_value) ** (1.0 / years) - 1.0) * 100.0
    return round(cagr, 2)
