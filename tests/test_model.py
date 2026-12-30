"""Tests for Module E: Predictive churn modelling and leakage guards."""

import numpy as np

from src.models.train_churn import (
    CATEGORICAL_FEATURES,
    EXCLUDED_FEATURES,
    NUMERIC_FEATURES,
    assign_risk_tier,
    evaluate_predictions,
)


def test_no_target_or_id_leakage_in_model_features():
    all_features = set(NUMERIC_FEATURES + CATEGORICAL_FEATURES)
    overlap = all_features.intersection(EXCLUDED_FEATURES)
    assert overlap == set()
    assert "customerID" not in all_features
    assert "Churn" not in all_features
    assert "churn_flag" not in all_features


def test_evaluate_predictions_returns_valid_metrics():
    y_true = np.array([0, 0, 1, 1, 0, 1, 0, 0])
    y_prob = np.array([0.1, 0.2, 0.8, 0.7, 0.3, 0.9, 0.4, 0.15])
    metrics = evaluate_predictions(y_true, y_prob, threshold=0.5)

    assert 0.0 <= metrics["roc_auc"] <= 1.0
    assert 0.0 <= metrics["pr_auc"] <= 1.0
    assert 0.0 <= metrics["brier_score"] <= 1.0
    assert metrics["confusion_matrix"]["tp"] == 3
    assert metrics["confusion_matrix"]["tn"] == 5


def test_assign_risk_tier_boundaries():
    assert assign_risk_tier(0.70) == "High Risk (>=65%)"
    assert assign_risk_tier(0.50) == "Medium Risk (35-64%)"
    assert assign_risk_tier(0.20) == "Low Risk (<35%)"
