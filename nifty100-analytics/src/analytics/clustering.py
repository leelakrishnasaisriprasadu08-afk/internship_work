"""Company clustering pipeline (D-19 -> output/cluster_labels.csv).

Uses numpy/scipy k-means clustering on standardized profitability, margin, leverage,
and cash-flow features so it works with zero extra dependencies beyond scipy.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from scipy.cluster.vq import kmeans2

from src.etl.normaliser import normalize_dataframe_ids

load_dotenv()

DEFAULT_DB_PATH = Path(os.getenv("DATABASE_PATH", "data/nifty100.db"))
DEFAULT_OUTPUT_PATH = Path(os.getenv("OUTPUT_DIR", "output")) / "cluster_labels.csv"

FEATURE_COLS = [
    "return_on_equity_pct",
    "operating_profit_margin_pct",
    "net_profit_margin_pct",
    "asset_turnover",
    "fcf_margin_pct",
]


def assign_clusters(features_df: pd.DataFrame, n_clusters: int = 4, random_state: int = 42) -> pd.DataFrame:
    """Standardize feature columns and cluster rows with scipy kmeans2."""
    out = features_df.copy()
    mat = out[FEATURE_COLS].copy()
    mat = mat.fillna(mat.median(numeric_only=True)).fillna(0.0)

    std = mat.std(ddof=0).replace(0, 1.0)
    z = ((mat - mat.mean()) / std).to_numpy(dtype=float)

    rng = np.random.default_rng(random_state)
    centroids, labels = kmeans2(z, n_clusters, minit="++", seed=int(rng.integers(0, 1_000_000)))

    # Derive readable cluster names ordered by centroid ROE + OPM score
    scores = {i: float(centroids[i, 0] + centroids[i, 1]) for i in range(n_clusters)}
    ranked_ids = [k for k, _ in sorted(scores.items(), key=lambda kv: kv[1], reverse=True)]
    label_names = [
        "Quality Compounders",
        "Profitable Growers",
        "Steady Core",
        "Turnaround / Low-Margin",
    ]
    id_to_name = {
        cid: label_names[idx] if idx < len(label_names) else f"Cluster {idx + 1}"
        for idx, cid in enumerate(ranked_ids)
    }

    out["cluster_id"] = labels
    out["cluster_label"] = [id_to_name[int(l)] for l in labels]
    return out


def generate_cluster_labels(
    db_path: Path = DEFAULT_DB_PATH,
    output_path: Path = DEFAULT_OUTPUT_PATH,
) -> pd.DataFrame:
    """Build cluster labels for all 92 companies, save CSV and DB table."""
    with sqlite3.connect(db_path) as conn:
        companies = normalize_dataframe_ids(
            pd.read_sql_query("SELECT company_id, company_name FROM companies", conn)
        )
        ratios = normalize_dataframe_ids(pd.read_sql_query("SELECT * FROM financial_ratios", conn))

    latest = (
        ratios.dropna(subset=["fiscal_year_num"])
        .sort_values(["company_id", "fiscal_year_num"])
        .drop_duplicates(subset=["company_id"], keep="last")
    )
    merged = companies.merge(latest, on="company_id", how="left")
    clustered = assign_clusters(merged, n_clusters=4, random_state=42)

    cols = ["company_id", "company_name", "broad_sector", "year"] + FEATURE_COLS + ["cluster_id", "cluster_label"]
    out = clustered[cols].sort_values(["cluster_id", "company_id"]).reset_index(drop=True)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(output_path, index=False)

    with sqlite3.connect(db_path) as conn:
        out[["company_id", "cluster_id", "cluster_label"]].to_sql(
            "cluster_labels", conn, if_exists="replace", index=False
        )

    print(f"Wrote {len(out)} cluster assignments to {output_path} and DB table `cluster_labels`.")
    for lbl, cnt in out["cluster_label"].value_counts().items():
        print(f"  - {lbl}: {cnt} companies")
    return out


if __name__ == "__main__":
    generate_cluster_labels()
