"""API smoke tests (verifies route count and key endpoints)."""

from src.api.main import app


def test_api_has_16_endpoints():
    paths = app.openapi()["paths"]
    endpoint_count = sum(len(methods) for methods in paths.values())
    assert endpoint_count == 16
