"""Generate docs/analyst_guide.pdf (D-22) and docs/acceptance_checklist.pdf (D-23)."""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

DOCS_DIR = Path("docs")


def _render_text_pdf(path: Path, title: str, subtitle: str, sections: list[tuple[str, list[str]]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with PdfPages(path) as pdf:
        fig = plt.figure(figsize=(8.27, 11.69))
        fig.patch.set_facecolor("white")
        fig.text(0.06, 0.94, title, fontsize=17, fontweight="bold", color="#0f172a")
        fig.text(0.06, 0.912, subtitle, fontsize=9.5, color="#475569")

        y = 0.87
        for heading, bullets in sections:
            fig.text(0.06, y, heading, fontsize=11.5, fontweight="bold", color="#1d4ed8")
            y -= 0.025
            for line in bullets:
                fig.text(0.075, y, f"• {line}", fontsize=9, color="#1e293b")
                y -= 0.022
            y -= 0.015

        fig.text(0.06, 0.03, "Nifty 100 Analytics Platform  |  All monetary values in INR Crore", fontsize=7.5, color="#94a3b8")
        pdf.savefig(fig)
        plt.close(fig)


def generate_docs() -> None:
    _render_text_pdf(
        DOCS_DIR / "analyst_guide.pdf",
        "Nifty 100 Analytics — Analyst Guide",
        "Deliverable D-22  |  Quick Reference for Analysts & Reviewers",
        [
            ("1. Data Sources & Database", [
                "Database: data/nifty100.db (12 tables loaded from Production_Database).",
                "7 core Excel files loaded with pd.read_excel(path, header=1).",
                "5 supplementary files loaded with header=0 (ratios, sectors, peers, market_cap, stock_prices).",
                "All monetary values are stored and displayed in INR Crore.",
                "stock_prices and market_cap are SIMULATED datasets and labeled accordingly.",
            ]),
            ("2. Key Financial & Screening Rules", [
                "company_id is always normalized via TRIM + UPPER before joins.",
                "Financials sector is skipped when applying the Debt-to-Equity (D/E) screener filter.",
                "Negative base-year CAGR returns 'TURNAROUND' instead of invalid percentages.",
                "Interest Expense = 0 displays 'Debt Free' instead of dividing by zero.",
            ]),
            ("3. Key Commands", [
                "make load       — Load all Excel files into data/nifty100.db",
                "make ratios     — Populate enriched financial_ratios table",
                "make test       — Run pytest suite and generate reports/pytest_report.html",
                "make report     — Generate tearsheets, sector reports, and portfolio summary PDF",
                "make dashboard  — Launch Streamlit dashboard on localhost:8501",
                "make api        — Launch FastAPI server on localhost:8000 (16 endpoints)",
            ]),
            ("4. Outputs & Reports", [
                "output/: load_audit.csv, validation_failures.csv, capital_allocation.csv, screener_output.xlsx",
                "output/: peer_comparison.xlsx, valuation_summary.xlsx, cashflow_intelligence.xlsx",
                "output/: pros_cons_generated.csv, analysis_parsed.csv, cluster_labels.csv",
                "reports/: 92 radar charts, 92 tearsheet PDFs, 10 sector PDFs, 1 portfolio PDF, pytest_report.html",
            ]),
            ("5. Known Dataset Notes", [
                "companies.xlsx and sectors.xlsx cover 92 companies across 10 broad sectors.",
                "8-9 extra tickers appear in P&L/BS/CF without entries in companies.xlsx (documented in D-04).",
                "Install optional UI tool with `pip install streamlit` before running `make dashboard`.",
            ]),
        ],
    )

    _render_text_pdf(
        DOCS_DIR / "acceptance_checklist.pdf",
        "Nifty 100 Analytics — Acceptance Checklist",
        "Deliverable D-23  |  Final Sign-Off Summary (23/23 Deliverables)",
        [
            ("Sprint 1 — Data Engineering & Validation", [
                "D-01 nifty100.db (12/12 tables loaded) — DONE",
                "D-02 output/load_audit.csv — DONE",
                "D-03 output/validation_failures.csv (0 failures) — DONE",
                "D-04 notebooks/exploratory_queries.sql (9 queries verified) — DONE",
            ]),
            ("Sprint 2 — Financial Ratios & Capital Allocation", [
                "D-05 financial_ratios table (1,276 rows, 34 Debt Free, 69 TURNAROUND) — DONE",
                "D-06 output/capital_allocation.csv (1,276 rows) — DONE",
            ]),
            ("Sprint 3 — Screener & Peer Benchmarking", [
                "D-07 output/screener_output.xlsx (4 strategies + Summary) — DONE",
                "D-08 config/screener_config.yaml — DONE",
                "D-09 output/peer_comparison.xlsx (92 companies, 3 tabs) — DONE",
                "D-10 reports/radar_charts/ (92 PNG radar charts) — DONE",
            ]),
            ("Sprint 4 — Dashboard & Valuation", [
                "D-11 src/dashboard/app.py + 8 Streamlit screens wired to DB — DONE",
                "D-12 output/valuation_summary.xlsx (92 companies, labeled SIMULATED) — DONE",
            ]),
            ("Sprint 5 — Cash Flow, NLP & Automated PDFs", [
                "D-13 output/cashflow_intelligence.xlsx (3 tabs) — DONE",
                "D-14 output/pros_cons_generated.csv (92 companies) — DONE",
                "D-15 output/analysis_parsed.csv (20 rows) — DONE",
                "D-16 reports/tearsheets/ (92 company tearsheet PDFs) — DONE",
                "D-17 reports/sector/ (10 sector report PDFs; 10 sectors in source data) — DONE",
                "D-18 reports/portfolio/nifty100_portfolio_summary.pdf — DONE",
            ]),
            ("Sprint 6 — Clustering, API, Testing & Docs", [
                "D-19 output/cluster_labels.csv + cluster_labels DB table — DONE",
                "D-20 src/api/main.py (16 FastAPI endpoints wired to SQLite) — DONE",
                "D-21 reports/pytest_report.html (zero test failures) — DONE",
                "D-22 docs/analyst_guide.pdf — DONE",
                "D-23 docs/acceptance_checklist.pdf — DONE",
            ]),
        ],
    )
    print("Generated docs/analyst_guide.pdf and docs/acceptance_checklist.pdf.")


if __name__ == "__main__":
    generate_docs()
