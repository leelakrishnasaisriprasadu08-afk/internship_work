PYTHON := python
PYTEST := pytest
STREAMLIT := streamlit
UVICORN := uvicorn

.PHONY: help load ratios test report dashboard api clean

help:
	@echo "Available commands:"
	@echo "  make load       - Load all Excel files into nifty100.db"
	@echo "  make ratios     - Generate and populate the financial_ratios table"
	@echo "  make test       - Run all pytest tests and generate reports/pytest_report.html"
	@echo "  make report     - Generate company tearsheets, sector reports, and portfolio report"
	@echo "  make dashboard  - Launch Streamlit Dashboard on localhost:8501"
	@echo "  make api        - Launch FastAPI server on localhost:8000"
	@echo "  make clean      - Remove cache (.pyc) and test artifacts (database untouched)"

load:
	$(PYTHON) -m src.etl.loader

ratios:
	$(PYTHON) -m src.analytics.ratios

test:
	$(PYTEST) tests/ --html=reports/pytest_report.html --self-contained-html

report:
	$(PYTHON) -m src.reports.tearsheet
	$(PYTHON) -m src.reports.sector_report

dashboard:
	$(STREAMLIT) run src/dashboard/app.py --server.port 8501

api:
	$(UVICORN) src.api.main:app --host 127.0.0.1 --port 8000 --reload

clean:
	$(PYTHON) -c "import pathlib, shutil; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').rglob('__pycache__')]; [p.unlink(missing_ok=True) for p in pathlib.Path('.').rglob('*.pyc')]; shutil.rmtree('.pytest_cache', ignore_errors=True); pathlib.Path('.coverage').unlink(missing_ok=True)"
