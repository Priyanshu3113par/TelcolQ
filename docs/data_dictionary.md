# TelcoIQ — Data Dictionary & Schema Reference

**Source Dataset:** IBM Telco Customer Churn (`WA_Fn-UseC_-Telco-Customer-Churn.csv`)  
**Scope:** Historical cross-sectional snapshot of 7,043 telecom customers and 21 original attributes.

## 1. Observed Source Columns (Raw)

| Column | Type | Description | Notes / Cleaning |
| --- | --- | --- | --- |
| `customerID` | `VARCHAR(20)` | Unique customer identifier (Primary Key) | Trimmed; checked for nulls & duplicates |
| `gender` | `VARCHAR(10)` | Customer gender (`Male`, `Female`) | Trimmed |
| `SeniorCitizen` | `TINYINT` | Senior citizen indicator (`1` = Yes, `0` = No) | Cast to integer |
| `Partner` | `VARCHAR(5)` | Has partner (`Yes`, `No`) | Trimmed |
| `Dependents` | `VARCHAR(5)` | Has dependents (`Yes`, `No`) | Trimmed |
| `tenure` | `INT` | Months with the company (`0`–`72`) | Validated `>= 0` |
| `PhoneService` | `VARCHAR(5)` | Subscribed to phone service (`Yes`, `No`) | Trimmed |
| `MultipleLines` | `VARCHAR(25)` | Multiple phone lines (`Yes`, `No`, `No phone service`) | Trimmed |
| `InternetService` | `VARCHAR(20)` | Internet tier (`DSL`, `Fiber optic`, `No`) | Trimmed |
| `OnlineSecurity` | `VARCHAR(25)` | Add-on online security (`Yes`, `No`, `No internet service`) | Trimmed |
| `OnlineBackup` | `VARCHAR(25)` | Add-on online backup (`Yes`, `No`, `No internet service`) | Trimmed |
| `DeviceProtection` | `VARCHAR(25)` | Add-on device protection (`Yes`, `No`, `No internet service`) | Trimmed |
| `TechSupport` | `VARCHAR(25)` | Add-on tech support (`Yes`, `No`, `No internet service`) | Trimmed |
| `StreamingTV` | `VARCHAR(25)` | Add-on streaming TV (`Yes`, `No`, `No internet service`) | Trimmed |
| `StreamingMovies` | `VARCHAR(25)` | Add-on streaming movies (`Yes`, `No`, `No internet service`) | Trimmed |
| `Contract` | `VARCHAR(20)` | Contract term (`Month-to-month`, `One year`, `Two year`) | Trimmed |
| `PaperlessBilling` | `VARCHAR(5)` | Paperless billing flag (`Yes`, `No`) | Trimmed |
| `PaymentMethod` | `VARCHAR(35)` | Billing method (`Electronic check`, `Mailed check`, `Bank transfer (automatic)`, `Credit card (automatic)`) | Trimmed |
| `MonthlyCharges` | `DECIMAL(10,2)` | Monthly billed amount ($) — **revenue proxy, not profit** | Validated `>= 0` |
| `TotalCharges` | `DECIMAL(12,2)` | Cumulative historical charges ($) | 11 blank values (`tenure == 0`) set to `0.00` |
| `Churn` | `VARCHAR(5)` | Historical churn label (`Yes`, `No`) | Target variable |

## 2. Derived Analytical Columns

| Column | Type | Formula / Definition |
| --- | --- | --- |
| `total_charges_imputed` | `TINYINT` | `1` if `TotalCharges` was blank in raw CSV, else `0` |
| `churn_flag` | `TINYINT` | `1` if `Churn == 'Yes'`, else `0` |
| `tenure_band` | `VARCHAR(30)` | `0-6m (New)`, `7-12m (Early)`, `13-24m (Growing)`, `25-48m (Established)`, `49m+ (Long-term)` |
| `charge_band` | `VARCHAR(30)` | `Low (<$35)`, `Medium ($35-$69.99)`, `High ($70-$94.99)`, `Very High ($95+)` |
| `num_add_on_services` | `INT` | Count (`0`–`6`) of `Yes` across the 6 optional internet add-on services |
| `is_auto_pay` | `TINYINT` | `1` if `PaymentMethod` contains `automatic`, else `0` |
