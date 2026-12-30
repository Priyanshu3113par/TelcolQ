# TelcoIQ — Exploratory & Statistical Analysis Findings

> **Methodological Note:** All findings below reflect observational associations in cross-sectional historical data ($N = 7,043$). They do **not** establish causal relationships.

## 1. Categorical Associations with Churn (Chi-Square & Cramér's V)

| Feature | Chi-Square | DoF | p-value | Cramér's V (Effect Size) |
| --- | ---: | ---: | ---: | ---: |
| Contract | 1184.60 | 2 | 5.86e-258 | 0.4098 |
| tenure_band | 927.33 | 4 | 2.00e-199 | 0.3621 |
| InternetService | 732.31 | 2 | 9.57e-160 | 0.3220 |
| PaymentMethod | 648.14 | 3 | 3.68e-140 | 0.3027 |
| charge_band | 383.71 | 3 | 7.47e-83 | 0.2325 |
| PaperlessBilling | 258.28 | 1 | 4.07e-58 | 0.1911 |
| Dependents | 189.13 | 1 | 4.92e-43 | 0.1634 |
| SeniorCitizen | 159.43 | 1 | 1.51e-36 | 0.1500 |
| Partner | 158.73 | 1 | 2.14e-36 | 0.1497 |

## 2. Numeric Comparisons: Churned vs. Retained (Mann-Whitney U)

| Feature | Churned Median | Retained Median | p-value | Rank-Biserial r |
| --- | ---: | ---: | ---: | ---: |
| tenure | 10.00 | 38.00 | 2.42e-208 | 0.4797 |
| MonthlyCharges | 79.65 | 64.43 | 3.31e-54 | -0.2416 |
| TotalCharges | 703.55 | 1679.53 | 5.69e-83 | 0.3007 |
| num_add_on_services | 2.00 | 2.00 | 4.74e-07 | 0.0768 |

## 3. Generated Visualisations

- `reports/figures/churn_by_contract.png`
- `reports/figures/churn_by_tenure_band.png`
- `reports/figures/monthly_charges_distribution.png`
