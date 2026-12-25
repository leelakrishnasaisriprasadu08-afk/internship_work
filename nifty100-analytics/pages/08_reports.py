"""Screen 08: Reports Center."""

from pathlib import Path
import streamlit as st

from src.dashboard.utils.ui import inject_theme, kpi_card, page_header, section_title

inject_theme()
page_header(
    "Reports Center",
    "Inventory of all generated Excel workbooks, CSV exports, radar charts, tearsheets, and PDF reports.",
    badges=[("AUTOMATED OUTPUTS", "blue"), ("23/23 DELIVERABLES", "green")],
)

folders = [
    ("Output CSV / XLSX", Path("output")),
    ("Radar Charts (PNG)", Path("reports/radar_charts")),
    ("Tearsheets (PDF)", Path("reports/tearsheets")),
    ("Sector Reports (PDF)", Path("reports/sector")),
    ("Portfolio PDF", Path("reports/portfolio")),
    ("Docs (PDF)", Path("docs")),
]

cols = st.columns(3)
for idx, (label, folder) in enumerate(folders):
    count = len([p for p in folder.iterdir() if p.is_file()]) if folder.exists() else 0
    with cols[idx % 3]:
        kpi_card(label, str(count), f"`{folder}`")
        if idx == 2:
            st.write("")

for label, folder in folders:
    if folder.exists():
        files = sorted(p.name for p in folder.iterdir() if p.is_file())
        if files and len(files) <= 20:
            section_title(f"{label} ({len(files)})")
            st.write(", ".join(f"`{name}`" for name in files))
