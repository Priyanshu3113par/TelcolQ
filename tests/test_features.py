"""Tests for Module D: Customer segmentation (no target leakage)."""

import pandas as pd

from src.features.segmentation import KMEANS_FEATURES, assign_rule_based_segment, fit_kmeans_segments


def test_rule_based_segmentation_does_not_require_churn():
    row_new_high = pd.Series({"tenure": 4, "MonthlyCharges": 85.0})
    row_long_std = pd.Series({"tenure": 48, "MonthlyCharges": 45.0})
    row_mid = pd.Series({"tenure": 24, "MonthlyCharges": 75.0})

    assert assign_rule_based_segment(row_new_high) == "New High-Spend"
    assert assign_rule_based_segment(row_long_std) == "Long-Term Standard"
    assert assign_rule_based_segment(row_mid) == "Established Mid-Tenure"


def test_kmeans_features_exclude_target_columns():
    assert "Churn" not in KMEANS_FEATURES
    assert "churn_flag" not in KMEANS_FEATURES


def test_kmeans_segmentation_returns_valid_cluster_labels():
    df = pd.DataFrame(
        {
            "tenure": [1, 2, 10, 40, 50, 60],
            "MonthlyCharges": [20.0, 25.0, 80.0, 50.0, 90.0, 95.0],
            "TotalCharges": [20.0, 50.0, 800.0, 2000.0, 4500.0, 5700.0],
            "num_add_on_services": [0, 1, 3, 2, 5, 6],
        }
    )
    labels, sil = fit_kmeans_segments(df, n_clusters=2, random_state=42)
    assert len(labels) == len(df)
    assert set(labels.unique()).issubset({0, 1})
    assert -1.0 <= sil <= 1.0
