# TelcoIQ — Customer Intelligence, Churn Prediction & Retention Decision System

TelcoIQ is an end-to-end data analytics, SQL, machine learning, and retention decision-support project built on the IBM Telco Customer Churn dataset (`N = 7,043`). Beyond predicting churn risk, TelcoIQ connects calibrated churn probabilities to a **budget-constrained Retention ROI Simulator** so management can evaluate campaign economics, break-even save rates, and customer prioritisation under explicit assumptions.

## Key Verified Results

- **Dataset:** 7,043 customer records (0 rejected; 11 blank `TotalCharges` for `tenure == 0` new customers imputed to `$0.00` and flagged).
- **Overall Churn Rate:** 26.54% (1,869 churned / 5,174 retained).
- **MRR Exposure:** $139,130.85/month out of $456,116.60 total MRR proxy.
- **Predictive Model:** Calibrated `LogisticRegression` achieved **0.8458 ROC-AUC** on the 20% stratified held-out test set ($n = 1,409$, threshold `0.36`, F1 `0.6301`).
- **Retention Simulator:** Under $50/customer cost and a 12-month revenue-proxy horizon, break-even save rates range from **5.45%** ($10k budget) to **8.34%** ($100k budget).

## Repository Structure

```text
TelcoIQ/
├── data/
│   ├── raw/                  # Immutable raw CSV (WA_Fn-UseC_-Telco-Customer-Churn.csv)
│   └── processed/            # cleaned_customers.csv, segmented_customers.csv, customer_risk_scores.csv
├── notebooks/                # 01_data_understanding .. 05_model_experimentation
├── sql/                      # 01_database_schema.sql .. 06_business_insights.sql (15+ documented queries)
├── src/
│   ├── data_processing/      # clean_data.py, validate_data.py, load_to_mysql.py
│   ├── features/             # eda_stats.py, segmentation.py
│   ├── models/               # train_churn.py
│   ├── business/             # retention_roi.py
│   └── run_all.py            # End-to-end pipeline runner
├── reports/                  # Quality, EDA, Model, ROI, and Management reports + figures/
├── powerbi/                  # Dashboard DAX measures & 4-page layout blueprint
├── tests/                    # Pytest suite (data, features, model, retention ROI)
├── docs/                     # Data dictionary
├── .github/workflows/tests.yml
├── requirements.txt
└── .env.example
```

## Quickstart

### 1. Environment Setup
```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Run the Full Analytical Pipeline
```powershell
python -m src.run_all
```

### 3. Load into MySQL 8 & Run SQL Analytics
1. Copy `.env.example` to `.env` and set your `MYSQL_USER` / `MYSQL_PASSWORD`.
2. Load the cleaned dataset into MySQL:
   ```powershell
   python -m src.data_processing.load_to_mysql
   ```
3. Execute `sql/02_data_validation.sql` through `sql/06_business_insights.sql` in MySQL Workbench or `mysql` CLI to reconcile SQL counts against Python.

### 4. Run Automated Tests
```powershell
pytest tests/ -v
```

## Limitations & Ethical Notes
- Historical cross-sectional data cannot establish causal churn drivers or real campaign uplift.
- `MonthlyCharges` is a gross revenue proxy, **not** verified profit.
- Assumed save rates (10%–30%) are hypothetical inputs requiring controlled A/B testing before production rollout.
