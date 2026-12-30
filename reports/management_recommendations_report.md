# TelcoIQ — Business Findings & Management Recommendations Report

## 1. Executive Summary

An analysis of **7,043** historical telecom customer records shows an overall churn rate of **26.54%** (**1,869** churned customers), representing **$139,130.85** in monthly recurring revenue (MRR) exposure out of **$456,116.60** total MRR. Attrition is strongly concentrated among **month-to-month contracts**, **early-tenure customers** (median tenure of 10 months for churned vs. 38 months for retained), **Fiber optic** subscribers, and **electronic check** payers.

A calibrated **Logistic Regression** churn model achieves **0.8458 ROC-AUC** on held-out test data ($N = 1,409$), outperforming or matching tree-based alternatives while remaining fully interpretable. Connecting these calibrated risk scores to a budget-constrained **Retention ROI Simulator** demonstrates that under illustrative assumptions ($50/customer cost, 12-month horizon, 10%–30% hypothetical save rate), targeting the highest expected-benefit customers yields positive expected revenue protection, with break-even save rates between **5.45% and 8.34%** across tested budgets ($10k–$100k).

## 2. Data and Methodology

- **Source:** IBM Telco Customer Churn dataset (`WA_Fn-UseC_-Telco-Customer-Churn.csv`), a cross-sectional snapshot of 7,043 customers and 21 attributes.
- **Cleaning & Validation:** Zero missing or duplicate `customerID` records. Eleven blank `TotalCharges` entries corresponded exclusively to new customers (`tenure == 0`, `Churn == "No"`) and were imputed to `$0.00` (flagged via `total_charges_imputed = 1`) rather than deleted, preserving all 7,043 records.
- **Analytical Workflow:** Statistical hypothesis testing (Chi-square with Cramér's V; Mann-Whitney U with rank-biserial correlation), rule-based and K-Means segmentation (strictly excluding `Churn` to prevent target leakage), calibrated binary classification on an 80/20 stratified split, and budget-constrained retention ROI simulation.

## 3. Churn Patterns (Observational Associations)

Statistical testing confirms strong, statistically significant associations ($p < 0.001$) with churn across contract, lifecycle, service, and billing dimensions:

1. **Contract Type (Cramér's V = 0.4098):** The strongest categorical predictor. Month-to-month customers churn at substantially higher rates than one-year or two-year contract holders.
2. **Customer Tenure (Rank-biserial $r = 0.4797$; Tenure Band Cramér's V = 0.3621):** Churned customers have a median tenure of **10.0 months** compared to **38.0 months** for retained customers.
3. **Internet Service (Cramér's V = 0.3220) & Payment Method (Cramér's V = 0.3027):** Fiber optic subscribers and electronic check users exhibit elevated churn compared to DSL/no-internet and automatic-payment cohorts.
4. **Monthly Spend (Rank-biserial $r = -0.2416$):** Churned customers carry a higher median monthly bill (**$79.65**) than retained customers (**$64.43**).

## 4. Predictive Results

Three models were trained with 5-fold sigmoid probability calibration on the training split ($n = 5,634$) and evaluated on the held-out test set ($n = 1,409$, 26.54% churn):

| Model | Tuned Threshold | Precision | Recall | F1-Score | ROC-AUC | PR-AUC | Brier Score |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **LogisticRegression** | **0.36** | **0.5690** | **0.7059** | **0.6301** | **0.8458** | **0.6545** | **0.1359** |
| RandomForest | 0.34 | 0.5533 | 0.7353 | 0.6315 | 0.8441 | 0.6566 | 0.1359 |
| XGBoost | 0.33 | 0.5440 | 0.7433 | 0.6282 | 0.8457 | 0.6623 | 0.1351 |

- **Selected Model:** `LogisticRegression` (highest test ROC-AUC at **0.8458**; threshold **0.36** balances 70.59% recall against 56.90% precision).
- **Caveat:** Predicted probabilities reflect historical attrition risk, not guaranteed churn or intervention persuadability.

## 5. Revenue Exposure

- **Total Monthly Recurring Revenue (MRR Proxy):** $456,116.60
- **Churned MRR Exposure:** **$139,130.85 / month** (30.50% of total MRR, higher than the 26.54% customer churn rate because churned customers pay more per month on average).
- **Annualised Exposure Proxy (12 months):** ~$1.67M gross revenue at risk if attrition continues unchecked. *(Note: `MonthlyCharges` is gross revenue, not profit or contribution margin.)*

## 6. Retention Scenarios

Using the Retention ROI Simulator ($50 campaign cost/customer, 12-month horizon, gross revenue proxy, positive-net-benefit filter enabled):

- **$10,000 Budget (200 customers):** Break-even save rate is **5.45%**. At a 20% assumed save rate, expected retention is **32.0 customers**, protecting **$36,685** in revenue proxy (**266.9% ROI**).
- **$25,000 Budget (500 customers):** Break-even save rate is **6.07%**. At a 20% assumed save rate, expected retention is **74.7 customers**, protecting **$82,339** in revenue proxy (**229.4% ROI**).
- **$100,000 Budget at 10% Save Rate:** The positive-net-benefit guard caps targeting at **1,346 customers** (**$67,300** spent) rather than exhausting the full $100k budget on low-return accounts.

## 7. Recommendations

| Priority | Action | Owner | Expected Measurement | Key Risks |
| --- | --- | --- | --- | --- |
| **1 (High)** | Pilot a controlled A/B retention offer for **New High-Spend** & **Month-to-Month** customers (`churn_probability >= 0.36`) | CRM / Retention Marketing | Incremental save rate vs. holdout control group; net revenue protected | Offers may cannibalise customers who would have stayed anyway |
| **2 (High)** | Incentivise migration from **Electronic Check** to **Auto-Pay** and offer 1-year contract upgrade paths at months 3–6 | Billing & Product Ops | Auto-pay adoption rate; 6-month cohort retention lift | Upfront discount cost if not gated by tenure/spend |
| **3 (Medium)** | Review **Fiber Optic** onboarding and service quality / pricing perception in the first 90 days | Customer Experience / Network Ops | First-90-day churn rate and NPS among Fiber subscribers | Observational data cannot separate price sensitivity from service issues |

## 8. Limitations

1. **Cross-sectional snapshot:** The dataset lacks longitudinal monthly event histories and timestamps.
2. **No campaign uplift data:** Assumed save rates (10%–30%) are hypothetical; churn probability measures risk, not persuadability.
3. **Revenue vs. profit:** `MonthlyCharges` is used as a gross revenue proxy because verified customer contribution margins are unavailable.
