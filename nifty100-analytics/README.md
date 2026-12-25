# Nifty 100 Analytics

End-to-end financial analytics platform covering ETL ingestion, validation, ratio & CAGR analytics, peer benchmarking, clustering, stock screening, NLP parsing, automated PDF/Excel reporting, a Streamlit dashboard (8 screens), and a FastAPI server (16 endpoints).

## Quick Reference — Key Commands

```bash
make load       # Load all Excel files into data/nifty100.db
make ratios     # Generate and populate the financial_ratios table
make test       # Run all pytest tests and generate reports/pytest_report.html
make report     # Generate company tearsheets, sector reports, and portfolio report
make dashboard  # Launch Streamlit Dashboard on http://localhost:8501
make api        # Launch FastAPI server on http://localhost:8000
make clean      # Remove cache (.pyc) and test artifacts (DB untouched)
```

> **Windows tip:** If `make` is not installed, run the underlying Python/pytest/streamlit/uvicorn commands shown in `Makefile` directly.

## Important Rules

1. Use `pd.read_excel(path, header=1)` for all 7 core Excel files (the 5 supplementary/simulated files have no banner row and use `header=0`).
2. Always normalize `company_id` (trim spaces and convert to uppercase) before joins.
3. All monetary values are stored in **INR Crore**.
4. Skip the **Financials** sector when applying the D/E screener filter.
5. If CAGR has a negative base year, return `TURNAROUND` instead of calculating CAGR.
6. If `Interest Expense = 0`, display `Debt Free` instead of dividing by zero.
7. Clearly label simulated datasets (`stock_prices`, `market_cap`) as `SIMULATED` in dashboards and reports.
8. Run `make test` before every Git commit. Zero test failures are mandatory.

## Project Deliverables Tracker

All 23 deliverables are generated and verified.

| ID | Sprint | Deliverable | Location | Status |
| --- | --- | --- | --- | --- |
| D-01 | Sprint 1 | nifty100.db | `data/nifty100.db` | Done (12/12 tables) |
| D-02 | Sprint 1 | load_audit.csv | `output/load_audit.csv` | Done |
| D-03 | Sprint 1 | validation_failures.csv | `output/validation_failures.csv` | Done (0 failures) |
| D-04 | Sprint 1 | exploratory_queries.sql | `notebooks/exploratory_queries.sql` | Done (9 queries) |
| D-05 | Sprint 2 | financial_ratios table | `data/nifty100.db → financial_ratios` | Done (1,276 rows) |
| D-06 | Sprint 2 | capital_allocation.csv | `output/capital_allocation.csv` | Done (1,276 rows) |
| D-07 | Sprint 3 | screener_output.xlsx | `output/screener_output.xlsx` | Done |
| D-08 | Sprint 3 | screener_config.yaml | `config/screener_config.yaml` | Done |
| D-09 | Sprint 3 | peer_comparison.xlsx | `output/peer_comparison.xlsx` | Done (92 companies) |
| D-10 | Sprint 3 | 92 Radar Charts | `reports/radar_charts/` | Done (92 PNGs) |
| D-11 | Sprint 4 | Streamlit Dashboard (8 Screens) | `src/dashboard/app.py` | Done |
| D-12 | Sprint 4 | valuation_summary.xlsx | `output/valuation_summary.xlsx` | Done (SIMULATED) |
| D-13 | Sprint 5 | cashflow_intelligence.xlsx | `output/cashflow_intelligence.xlsx` | Done (3 tabs) |
| D-14 | Sprint 5 | pros_cons_generated.csv | `output/pros_cons_generated.csv` | Done (92 rows) |
| D-15 | Sprint 5 | analysis_parsed.csv | `output/analysis_parsed.csv` | Done (20 rows) |
| D-16 | Sprint 5 | 92 Company Tearsheets | `reports/tearsheets/` | Done (92 PDFs) |
| D-17 | Sprint 5 | Sector Reports | `reports/sector/` | Done (10 PDFs — 10 sectors in data) |
| D-18 | Sprint 5 | Portfolio Summary PDF | `reports/portfolio/` | Done (1 PDF) |
| D-19 | Sprint 6 | cluster_labels.csv | `output/cluster_labels.csv` | Done (92 rows) |
| D-20 | Sprint 6 | FastAPI Server (16 Endpoints) | `src/api/main.py` | Done (16 live endpoints) |
| D-21 | Sprint 6 | pytest_report.html | `reports/pytest_report.html` | Done |
| D-22 | Sprint 6 | analyst_guide.pdf | `docs/analyst_guide.pdf` | Done |
| D-23 | Sprint 6 | acceptance_checklist.pdf | `docs/acceptance_checklist.pdf` | Done |
