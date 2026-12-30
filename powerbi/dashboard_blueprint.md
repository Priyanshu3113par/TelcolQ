# TelcoIQ — Four-Page Power BI Dashboard Blueprint

## Data Sources to Connect in Power BI Desktop
1. `data/processed/cleaned_customers.csv` (or MySQL `telcoiq.customers`)
2. `data/processed/customer_risk_scores.csv` (model probabilities & risk tiers)
3. `reports/retention_scenarios.csv` (pre-computed sensitivity grid)

## Core DAX Measures

```dax
Total Customers = COUNTROWS(cleaned_customers)

Churned Customers = SUM(cleaned_customers[churn_flag])

Churn Rate % = DIVIDE([Churned Customers], [Total Customers], 0)

Total MRR Proxy = SUM(cleaned_customers[MonthlyCharges])

Churned MRR Exposure =
CALCULATE(
    SUM(cleaned_customers[MonthlyCharges]),
    cleaned_customers[churn_flag] = 1
)

Avg Monthly Charges = AVERAGE(cleaned_customers[MonthlyCharges])
```

### What-If Parameters for Page 4 (Retention Decision Simulator)
- `Retention Budget ($)`: `GENERATESERIES(5000, 100000, 5000)` (Default: `25000`)
- `Campaign Cost per Customer ($)`: `GENERATESERIES(10, 150, 10)` (Default: `50`)
- `Assumed Save Rate`: `GENERATESERIES(0.05, 0.50, 0.05)` (Default: `0.20`)
- `Horizon (Months)`: `12` (fixed or parameter `GENERATESERIES(3, 24, 3)`)

```dax
Max Targetable Customers =
INT(DIVIDE([Retention Budget ($) Value], [Campaign Cost per Customer ($) Value], 0))

Expected Benefit (Revenue Proxy) =
SUMX(
    TOPN(
        [Max Targetable Customers],
        FILTER(
            customer_risk_scores,
            customer_risk_scores[churn_probability]
                * [Assumed Save Rate Value]
                * customer_risk_scores[MonthlyCharges] * 12
                > [Campaign Cost per Customer ($) Value]
        ),
        customer_risk_scores[churn_probability] * customer_risk_scores[MonthlyCharges],
        DESC
    ),
    customer_risk_scores[churn_probability]
        * [Assumed Save Rate Value]
        * customer_risk_scores[MonthlyCharges] * 12
)
```

## Page-by-Page Layout

1. **Page 1 — Executive Overview:** KPI cards (`Total Customers`, `Churned Customers`, `Churn Rate %`, `Avg Monthly Charges`, `Churned MRR Exposure`), churn distribution donut, key segment cards, data refresh date & cross-sectional limitation banner.
2. **Page 2 — Customer Behaviour:** Churn rate by `tenure_band`, `Contract`, `PaymentMethod`, `InternetService`, and `num_add_on_services` with explicit sample sizes (`n=...`) on data labels.
3. **Page 3 — Predictive Intelligence:** Risk distribution histogram (`churn_probability`), `risk_tier` breakdown, high-risk customer profile table, and held-out test model evaluation summary (Logistic Regression vs Random Forest vs XGBoost).
4. **Page 4 — Retention Decision Simulator:** What-If sliders for Budget, Cost per Customer, and Assumed Save Rate; selected customer count, expected customers retained, estimated revenue protected (proxy), expected net benefit, ROI %, and break-even save rate sensitivity chart.
