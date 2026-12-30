# TelcoIQ — Data Quality & Cleaning Report

Generated: 2026-12-30 05:50 UTC  
Raw source: `WA_Fn-UseC_-Telco-Customer-Churn.csv`  
Cleaned output: `P:/TelcolQ/data/processed/cleaned_customers.csv`

## 1. Record-Count Reconciliation

| Metric | Count | Notes |
| --- | ---: | --- |
| Source records loaded | 7,043 | Raw IBM Telco Customer Churn CSV |
| Missing `customerID` rows | 0 | Rejected if blank/null |
| Duplicate `customerID` rows | 0 | Deduplicated on `customerID` |
| Rejected / removed rows | 0 | Total rows dropped |
| **Final usable records** | **7,043** | **100% passed validation** |

## 2. Missing Value & Type-Conversion Investigation

- **Blank `TotalCharges` records:** 11 rows had whitespace (`" "`) in `TotalCharges`.
- **Root cause:** All 11 of 11 blank `TotalCharges` rows correspond to new customers with `tenure == 0` (and `Churn == "No"`).
- **Treatment:** Rather than deleting valid new-customer records, `TotalCharges` was set to `0.00` for `tenure == 0` records and flagged via `total_charges_imputed = 1` for full traceability.
- **Unexpected blank `TotalCharges` (`tenure > 0`):** 0 rows.
- **Negative tenure or charge values:** 0 rows.

## 3. Target Class Balance & Revenue Summary

- **Churned customers (`Churn = Yes`):** 1,869 (26.54%)
- **Retained customers (`Churn = No`):** 5,174 (73.46%)
- **Total Monthly Recurring Revenue (MRR proxy):** $456,116.60
- **Churned Monthly Recurring Revenue exposure:** $139,130.85

## 4. Derived Analytical Columns Added

To keep observed data distinct from derived analytical fields, the following columns were appended:
- `total_charges_imputed` (0/1): Indicates whether `TotalCharges` was imputed from blank.
- `churn_flag` (0/1): Numeric encoding of `Churn` (`Yes` = 1, `No` = 0).
- `tenure_band`: Lifecycle tier (`0-6m (New)`, `7-12m (Early)`, `13-24m (Growing)`, `25-48m (Established)`, `49m+ (Long-term)`).
- `charge_band`: Monthly charge tier (`Low (<$35)`, `Medium ($35-$69.99)`, `High ($70-$94.99)`, `Very High ($95+)`).
- `num_add_on_services`: Count (0–6) of subscribed optional services (`OnlineSecurity`, `OnlineBackup`, `DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies`).
- `is_auto_pay` (0/1): Whether `PaymentMethod` is automatic bank transfer or credit card.
