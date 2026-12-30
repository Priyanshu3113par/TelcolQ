# TelcoIQ — Predictive Churn Model Evaluation Report

## 1. Split & Class Balance

- **Total records:** 7,043
- **Stratified Train / Test split:** 5,634 / 1,409 (80% / 20%, `random_state=42`)
- **Train churn rate:** 26.54% | **Test churn rate:** 26.54%
- **Leakage controls:** `customerID`, `Churn`, `churn_flag`, and `total_charges_imputed` excluded from features; imputers, scalers, encoders, and sigmoid probability calibration fitted on training data only.

## 2. Held-Out Test Set Model Comparison (Calibrated Probabilities)

| Model | Threshold | Precision | Recall | F1-Score | ROC-AUC | PR-AUC | Brier Score |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LogisticRegression | 0.36 | 0.5690 | 0.7059 | 0.6301 | 0.8458 | 0.6545 | 0.1359 |
| RandomForest | 0.34 | 0.5533 | 0.7353 | 0.6315 | 0.8441 | 0.6566 | 0.1359 |
| XGBoost | 0.33 | 0.5440 | 0.7433 | 0.6282 | 0.8457 | 0.6623 | 0.1351 |

## 3. Selected Model & Limitations

- **Selected model:** `LogisticRegression` (Test ROC-AUC = 0.8458, chosen threshold = 0.36)
- **Interpretation note:** Predicted churn probability is a statistical risk estimate derived from cross-sectional historical data, **not** certainty and **not** evidence that a retention intervention will succeed (persuadability/uplift requires controlled experimentation).
