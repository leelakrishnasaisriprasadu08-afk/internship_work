"""Data quality and screener rule tests."""

import pandas as pd

from src.screener.engine import apply_de_filter


def test_de_filter_skips_financials_sector():
    df = pd.DataFrame(
        [
            {"company_id": "HDFCBANK", "sector": "Financials", "debt_to_equity": 6.5},
            {"company_id": "TCS", "sector": "IT", "debt_to_equity": 0.1},
            {"company_id": "HIGHDE", "sector": "Infra", "debt_to_equity": 2.5},
        ]
    )
    filtered = apply_de_filter(df, max_de=0.5)
    assert set(filtered["company_id"]) == {"HDFCBANK", "TCS"}
