"""Peer comparison analytics and 92 radar chart generator (D-09, D-10)."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from dotenv import load_dotenv

from src.etl.normaliser import normalize_dataframe_ids

load_dotenv()

DEFAULT_DB_PATH = Path(os.getenv("DATABASE_PATH", "data/nifty100.db"))
DEFAULT_PEER_XLSX = Path(os.getenv("OUTPUT_DIR", "output")) / "peer_comparison.xlsx"
DEFAULT_RADAR_DIR = Path(os.getenv("REPORTS_DIR", "reports")) / "radar_charts"

RADAR_METRICS = [
    ("return_on_equity_pct", "ROE %"),
    ("operating_profit_margin_pct", "OPM %"),
    ("net_profit_margin_pct", "NPM %"),
    ("asset_turnover", "Asset\nTurnover"),
    ("fcf_margin_pct", "FCF\nMargin %"),
]


def rank_within_sector(
    df: pd.DataFrame,
    metric_col: str,
    sector_col: str = "broad_sector",
    ascending: bool = False,
) -> pd.Series:
    """Rank companies within each sector for a given metric column."""
    return df.groupby(sector_col)[metric_col].rank(ascending=ascending, method="min")


def _load_peer_base(db_path: Path = DEFAULT_DB_PATH) -> pd.DataFrame:
    with sqlite3.connect(db_path) as conn:
        companies = normalize_dataframe_ids(
            pd.read_sql_query("SELECT company_id, company_name FROM companies", conn)
        )
        sectors = normalize_dataframe_ids(
            pd.read_sql_query("SELECT company_id, broad_sector, sub_sector FROM sectors", conn)
        )
        peers = normalize_dataframe_ids(
            pd.read_sql_query("SELECT company_id, peer_group_name, is_benchmark FROM peer_groups", conn)
        )
        ratios = normalize_dataframe_ids(pd.read_sql_query("SELECT * FROM financial_ratios", conn))

    ratios_latest = (
        ratios.dropna(subset=["fiscal_year_num"])
        .sort_values(["company_id", "fiscal_year_num"])
        .drop_duplicates(subset=["company_id"], keep="last")
    )

    df = (
        companies.merge(sectors.drop_duplicates("company_id"), on="company_id", how="left")
        .merge(peers.drop_duplicates("company_id"), on="company_id", how="left")
        .merge(ratios_latest.drop(columns=["broad_sector"], errors="ignore"), on="company_id", how="left")
    )
    return df


def generate_peer_comparison(
    db_path: Path = DEFAULT_DB_PATH,
    output_path: Path = DEFAULT_PEER_XLSX,
) -> pd.DataFrame:
    """Generate peer_comparison.xlsx with company ranks and sector medians (D-09)."""
    df = _load_peer_base(db_path)
    metric_cols = [m[0] for m in RADAR_METRICS]

    for col in metric_cols:
        df[f"{col}_rank"] = rank_within_sector(df, col, sector_col="broad_sector", ascending=False)

    sector_medians = (
        df.groupby("broad_sector")[metric_cols]
        .median(numeric_only=True)
        .round(2)
        .reset_index()
    )

    peer_group_summary = (
        df.dropna(subset=["peer_group_name"])
        .groupby("peer_group_name")[metric_cols]
        .median(numeric_only=True)
        .round(2)
        .reset_index()
    )

    cols = [
        "company_id",
        "company_name",
        "broad_sector",
        "sub_sector",
        "peer_group_name",
        "is_benchmark",
        "year",
    ] + metric_cols + [f"{c}_rank" for c in metric_cols] + ["debt_to_equity", "interest_coverage"]
    peer_table = df[[c for c in cols if c in df.columns]].sort_values(["broad_sector", "company_id"])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        peer_table.to_excel(writer, sheet_name="Peer Comparison", index=False)
        sector_medians.to_excel(writer, sheet_name="Sector Medians", index=False)
        peer_group_summary.to_excel(writer, sheet_name="Peer Groups", index=False)

    print(f"Wrote peer comparison ({len(peer_table)} companies) to {output_path}.")
    return peer_table


def generate_radar_charts(
    db_path: Path = DEFAULT_DB_PATH,
    output_dir: Path = DEFAULT_RADAR_DIR,
) -> int:
    """Generate 92 PNG radar charts comparing each company to its sector median (D-10)."""
    df = _load_peer_base(db_path)
    metric_cols = [m[0] for m in RADAR_METRICS]
    labels = [m[1] for m in RADAR_METRICS]

    # Normalize metrics to 0..100 percentile ranks across the Nifty 100 universe for balanced radar plots.
    norm_df = df.copy()
    for col in metric_cols:
        norm_df[col] = df[col].rank(pct=True) * 100.0
    sector_med_norm = norm_df.groupby("broad_sector")[metric_cols].median(numeric_only=True)

    angles = np.linspace(0, 2 * np.pi, len(labels), endpoint=False).tolist()
    angles += angles[:1]

    output_dir.mkdir(parents=True, exist_ok=True)
    count = 0

    for _, row in norm_df.iterrows():
        cid = row["company_id"]
        sector = row["broad_sector"] if pd.notna(row["broad_sector"]) else "Unknown"
        cname = row["company_name"] if pd.notna(row["company_name"]) else cid

        comp_vals = [float(row[c]) if pd.notna(row[c]) else 0.0 for c in metric_cols]
        comp_vals += comp_vals[:1]

        if sector in sector_med_norm.index:
            med_vals = [
                float(sector_med_norm.loc[sector, c]) if pd.notna(sector_med_norm.loc[sector, c]) else 0.0
                for c in metric_cols
            ]
        else:
            med_vals = [50.0] * len(metric_cols)
        med_vals += med_vals[:1]

        fig, ax = plt.subplots(figsize=(5, 5), subplot_kw={"polar": True})
        ax.plot(angles, comp_vals, linewidth=2, label=cid, color="#1f77b4")
        ax.fill(angles, comp_vals, alpha=0.25, color="#1f77b4")
        ax.plot(angles, med_vals, linewidth=1.8, linestyle="--", label=f"{sector} Median", color="#ff7f0e")
        ax.fill(angles, med_vals, alpha=0.10, color="#ff7f0e")

        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(labels, fontsize=9)
        ax.set_ylim(0, 100)
        ax.set_yticks([25, 50, 75, 100])
        ax.set_yticklabels(["25th", "50th", "75th", "100th"], fontsize=7, color="gray")
        ax.set_title(f"{cname} ({cid})\nvs. {sector} Median (Percentile)", fontsize=10, pad=18)
        ax.legend(loc="upper right", bbox_to_anchor=(1.22, 1.12), fontsize=8)

        fig.tight_layout()
        fig.savefig(output_dir / f"{cid}_radar.png", dpi=110)
        plt.close(fig)
        count += 1

    print(f"Generated {count} radar charts in {output_dir}.")
    return count


if __name__ == "__main__":
    generate_peer_comparison()
    generate_radar_charts()
