"""ETL normalization unit tests."""

from src.etl.normaliser import normalize_company_id


def test_normalize_company_id_trims_and_uppercases():
    assert normalize_company_id("  reliance  ") == "RELIANCE"
    assert normalize_company_id("tcs") == "TCS"
    assert normalize_company_id(None) == ""
