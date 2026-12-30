"""Predictive Churn Modelling pipeline (Module E)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Tuple

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CLEANED_PATH = PROJECT_ROOT / "data" / "processed" / "cleaned_customers.csv"
DEFAULT_SCORES_PATH = PROJECT_ROOT / "data" / "processed" / "customer_risk_scores.csv"
DEFAULT_METRICS_PATH = PROJECT_ROOT / "reports" / "model_metrics.json"
DEFAULT_REPORT_PATH = PROJECT_ROOT / "reports" / "model_evaluation_report.md"

# Strictly exclude identifiers, target columns, and post-hoc flags
EXCLUDED_FEATURES = {
    "customerID",
    "Churn",
    "churn_flag",
    "total_charges_imputed",
}

NUMERIC_FEATURES = ["SeniorCitizen", "tenure", "MonthlyCharges", "TotalCharges", "num_add_on_services", "is_auto_pay"]
CATEGORICAL_FEATURES = [
    "gender",
    "Partner",
    "Dependents",
    "PhoneService",
    "MultipleLines",
    "InternetService",
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
    "Contract",
    "PaperlessBilling",
    "PaymentMethod",
    "tenure_band",
    "charge_band",
]


def build_preprocessor() -> ColumnTransformer:
    """Build preprocessing transformer (fitted only on training data)."""
    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, NUMERIC_FEATURES),
            ("cat", categorical_transformer, CATEGORICAL_FEATURES),
        ],
        remainder="drop",
    )


def assign_risk_tier(prob: float) -> str:
    """Map predicted churn probability to an interpretable risk tier."""
    if prob >= 0.65:
        return "High Risk (>=65%)"
    if prob >= 0.35:
        return "Medium Risk (35-64%)"
    return "Low Risk (<35%)"


def evaluate_predictions(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> Dict[str, Any]:
    """Compute classification and probability calibration metrics."""
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    return {
        "threshold": round(float(threshold), 3),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
        "brier_score": round(float(brier_score_loss(y_true, y_prob)), 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def select_optimal_threshold(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """Select decision threshold maximizing F1-score on validation/training probabilities."""
    thresholds = np.linspace(0.20, 0.75, 56)
    best_thresh = 0.50
    best_f1 = -1.0
    for t in thresholds:
        score = f1_score(y_true, (y_prob >= t).astype(int), zero_division=0)
        if score > best_f1:
            best_f1 = score
            best_thresh = float(t)
    return round(best_thresh, 2)


def train_and_evaluate_models(
    cleaned_path: Path = DEFAULT_CLEANED_PATH,
    scores_path: Path = DEFAULT_SCORES_PATH,
    metrics_path: Path = DEFAULT_METRICS_PATH,
    report_path: Path = DEFAULT_REPORT_PATH,
    random_state: int = 42,
    test_size: float = 0.20,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Train Logistic Regression, Random Forest, and XGBoost on a stratified split,
    calibrate probabilities, evaluate on held-out test data, and export risk scores.
    """
    df = pd.read_csv(cleaned_path)
    feature_cols = NUMERIC_FEATURES + CATEGORICAL_FEATURES
    assert not any(c in EXCLUDED_FEATURES for c in feature_cols), "Target leakage detected in features!"

    X = df[feature_cols].copy()
    y = df["churn_flag"].values

    X_train, X_test, y_train, y_test, idx_train, idx_test = train_test_split(
        X, y, df.index, test_size=test_size, random_state=random_state, stratify=y
    )

    pos_weight = float((y_train == 0).sum() / max((y_train == 1).sum(), 1))

    candidates = {
        "LogisticRegression": LogisticRegression(
            max_iter=1000, class_weight="balanced", random_state=random_state
        ),
        "RandomForest": RandomForestClassifier(
            n_estimators=250, max_depth=8, class_weight="balanced", random_state=random_state, n_jobs=-1
        ),
        "XGBoost": XGBClassifier(
            n_estimators=200,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.85,
            colsample_bytree=0.85,
            scale_pos_weight=pos_weight,
            eval_metric="logloss",
            random_state=random_state,
        ),
    }

    results: Dict[str, Any] = {
        "dataset": {
            "total_rows": int(len(df)),
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
            "train_churn_rate": round(float(y_train.mean()), 4),
            "test_churn_rate": round(float(y_test.mean()), 4),
            "random_state": random_state,
        },
        "models": {},
    }

    best_model_name = ""
    best_roc_auc = -1.0
    best_calibrated_pipeline = None
    best_threshold = 0.50

    for name, estimator in candidates.items():
        base_pipeline = Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                ("classifier", estimator),
            ]
        )
        # Calibrate probabilities using 5-fold CV on training set only
        calibrated = CalibratedClassifierCV(estimator=base_pipeline, method="sigmoid", cv=5)
        calibrated.fit(X_train, y_train)

        train_probs = calibrated.predict_proba(X_train)[:, 1]
        opt_thresh = select_optimal_threshold(y_train, train_probs)

        test_probs = calibrated.predict_proba(X_test)[:, 1]
        metrics_default = evaluate_predictions(y_test, test_probs, threshold=0.50)
        metrics_optimal = evaluate_predictions(y_test, test_probs, threshold=opt_thresh)

        results["models"][name] = {
            "default_threshold_0.50": metrics_default,
            "business_tuned_threshold": metrics_optimal,
        }

        if metrics_optimal["roc_auc"] > best_roc_auc:
            best_roc_auc = metrics_optimal["roc_auc"]
            best_model_name = name
            best_calibrated_pipeline = calibrated
            best_threshold = opt_thresh

    results["selected_model"] = {
        "name": best_model_name,
        "roc_auc": best_roc_auc,
        "chosen_threshold": best_threshold,
    }

    # Score all customers using the selected calibrated model
    all_probs = best_calibrated_pipeline.predict_proba(X)[:, 1]
    scored_df = df[
        [
            "customerID",
            "Contract",
            "InternetService",
            "PaymentMethod",
            "tenure",
            "tenure_band",
            "MonthlyCharges",
            "charge_band",
            "TotalCharges",
            "Churn",
            "churn_flag",
        ]
    ].copy()
    scored_df["churn_probability"] = np.round(all_probs, 4)
    scored_df["risk_tier"] = scored_df["churn_probability"].apply(assign_risk_tier)
    scored_df["predicted_churn_flag"] = (scored_df["churn_probability"] >= best_threshold).astype(int)
    scored_df["dataset_split"] = "train"
    scored_df.loc[idx_test, "dataset_split"] = "test"

    scores_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.parent.mkdir(parents=True, exist_ok=True)

    scored_df.to_csv(scores_path, index=False)
    metrics_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    report_md = _render_model_report(results)
    report_path.write_text(report_md, encoding="utf-8")

    return scored_df, results


def _render_model_report(results: Dict[str, Any]) -> str:
    """Format model comparison results into a markdown report."""
    ds = results["dataset"]
    sel = results["selected_model"]
    rows = []
    for name, m_dict in results["models"].items():
        m = m_dict["business_tuned_threshold"]
        rows.append(
            f"| {name} | {m['threshold']:.2f} | {m['precision']:.4f} | {m['recall']:.4f} | "
            f"{m['f1_score']:.4f} | {m['roc_auc']:.4f} | {m['pr_auc']:.4f} | {m['brier_score']:.4f} |"
        )
    table = "\n".join(rows)
    return f"""# TelcoIQ — Predictive Churn Model Evaluation Report

## 1. Split & Class Balance

- **Total records:** {ds["total_rows"]:,}
- **Stratified Train / Test split:** {ds["train_rows"]:,} / {ds["test_rows"]:,} (80% / 20%, `random_state={ds["random_state"]}`)
- **Train churn rate:** {ds["train_churn_rate"]*100:.2f}% | **Test churn rate:** {ds["test_churn_rate"]*100:.2f}%
- **Leakage controls:** `customerID`, `Churn`, `churn_flag`, and `total_charges_imputed` excluded from features; imputers, scalers, encoders, and sigmoid probability calibration fitted on training data only.

## 2. Held-Out Test Set Model Comparison (Calibrated Probabilities)

| Model | Threshold | Precision | Recall | F1-Score | ROC-AUC | PR-AUC | Brier Score |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
{table}

## 3. Selected Model & Limitations

- **Selected model:** `{sel["name"]}` (Test ROC-AUC = {sel["roc_auc"]:.4f}, chosen threshold = {sel["chosen_threshold"]:.2f})
- **Interpretation note:** Predicted churn probability is a statistical risk estimate derived from cross-sectional historical data, **not** certainty and **not** evidence that a retention intervention will succeed (persuadability/uplift requires controlled experimentation).
"""


if __name__ == "__main__":
    _, res = train_and_evaluate_models()
    print("Model training complete. Selected:", res["selected_model"])
