"""Customer Intelligence & Segmentation module (Module D) — zero target leakage."""

from __future__ import annotations

from pathlib import Path
from typing import Tuple

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CLEANED_PATH = PROJECT_ROOT / "data" / "processed" / "cleaned_customers.csv"
DEFAULT_SEGMENTED_PATH = PROJECT_ROOT / "data" / "processed" / "segmented_customers.csv"

KMEANS_FEATURES = ["tenure", "MonthlyCharges", "TotalCharges", "num_add_on_services"]


def assign_rule_based_segment(row: pd.Series) -> str:
    """
    Assign a transparent, prospective customer segment using only non-target features.

    Never uses historical Churn or churn_flag to avoid target leakage.
    """
    tenure = row["tenure"]
    monthly = row["MonthlyCharges"]

    if tenure <= 12 and monthly >= 70.0:
        return "New High-Spend"
    if tenure <= 12:
        return "New Standard"
    if tenure > 36 and monthly >= 70.0:
        return "Long-Term High-Spend"
    if tenure > 36:
        return "Long-Term Standard"
    return "Established Mid-Tenure"


def fit_kmeans_segments(
    df: pd.DataFrame,
    n_clusters: int = 4,
    random_state: int = 42,
) -> Tuple[pd.Series, float]:
    """
    Fit K-Means on scaled numerical features (excluding Churn) and return
    (cluster_labels, silhouette_score).
    """
    X = df[KMEANS_FEATURES].copy()
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    model = KMeans(n_clusters=n_clusters, random_state=random_state, n_init=10)
    labels = model.fit_predict(X_scaled)
    sil = float(silhouette_score(X_scaled, labels))
    return pd.Series(labels, index=df.index, name="kmeans_cluster"), round(sil, 4)


def run_segmentation(
    cleaned_path: Path = DEFAULT_CLEANED_PATH,
    output_path: Path = DEFAULT_SEGMENTED_PATH,
    n_clusters: int = 4,
    random_state: int = 42,
) -> Tuple[pd.DataFrame, dict]:
    """Apply rule-based and K-Means segmentation and save the output dataset."""
    df = pd.read_csv(cleaned_path)
    df["business_segment"] = df.apply(assign_rule_based_segment, axis=1)

    clusters, sil_score = fit_kmeans_segments(df, n_clusters=n_clusters, random_state=random_state)
    df["kmeans_cluster"] = clusters

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)

    summary = (
        df.groupby("business_segment")
        .agg(
            customer_count=("customerID", "count"),
            churn_rate_pct=("churn_flag", lambda s: round(float(s.mean() * 100), 2)),
            avg_monthly_charges=("MonthlyCharges", lambda s: round(float(s.mean()), 2)),
            churned_mrr=("MonthlyCharges", lambda s: round(float(s[df.loc[s.index, "churn_flag"] == 1].sum()), 2)),
        )
        .reset_index()
        .to_dict(orient="records")
    )
    return df, {"silhouette_score": sil_score, "segments": summary}


if __name__ == "__main__":
    _, info = run_segmentation()
    print(f"Segmentation complete. K-Means silhouette score: {info['silhouette_score']}")
    for seg in info["segments"]:
        print(seg)
