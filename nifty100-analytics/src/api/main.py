"""FastAPI server for Nifty 100 Analytics (D-20: 16 Endpoints)."""

from fastapi import FastAPI

from src.api.routers import (
    companies,
    documents,
    health,
    peers,
    portfolio,
    screener,
    sectors,
    valuation,
)

app = FastAPI(
    title="Nifty 100 Analytics API",
    version="1.0.0",
    description=(
        "Financial analytics API for Nifty 100 companies. "
        "All monetary values are in INR Crore. "
        "Market price and market cap datasets are labeled SIMULATED."
    ),
)

app.include_router(health.router, tags=["Health"])
app.include_router(companies.router, prefix="/companies", tags=["Companies"])
app.include_router(screener.router, prefix="/screener", tags=["Screener"])
app.include_router(sectors.router, prefix="/sectors", tags=["Sectors"])
app.include_router(peers.router, prefix="/peers", tags=["Peers"])
app.include_router(valuation.router, prefix="/valuation", tags=["Valuation"])
app.include_router(portfolio.router, prefix="/portfolio", tags=["Portfolio"])
app.include_router(documents.router, prefix="/documents", tags=["Documents"])
