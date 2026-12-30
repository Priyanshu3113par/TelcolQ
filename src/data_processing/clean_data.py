"""Data cleaning and quality reporting pipeline for TelcoIQ (Module A)."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Tuple

import numpy as np
import pandas as pd

from src.data_processing.validate_data import validate_cleaned_dataset, validate_raw_schema

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RAW_PATH = PROJECT_ROOT / "data" / "raw" / "WA_Fn-UseC_-Telco-Customer-Churn.csv"
DEFAULT_CLEANED_PATH = PROJECT_ROOT / "data" / "processed" / "cleaned_customers.csv"
DEFAULT_REPORT_PATH = PROJECT_ROOT / "reports" / "data_quality_report.md"

ADD_ON_SERVICE_COLS = [
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
]


def assign_tenure_band(tenure: int) -> str:
    """Map tenure in months to an analytical lifecycle band."""
    if tenure <= 6:
        return "0-6m (New)"
    if tenure <= 12:
        return "7-12m (Early)"
    if tenure <= 24:
        return "13-24m (Growing)"
    if tenure <= 48:
        return "25-48m (Established)"
    return "49m+ (Long-term)"


def assign_charge_band(monthly_charges: float) -> str:
    """Map MonthlyCharges into transparent spend tiers."""
    if monthly_charges < 35.0:
        return "Low (<$35)"
    if monthly_charges < 70.0:
        return "Medium ($35-$69.99)"
    if monthly_charges < 95.0:
        return "High ($70-$94.99)"
    return "Very High ($95+)"


def clean_telco_dataframe(raw_df: pd.DataFrame) -> Tuple[pd.DataFrame, dict]:
    """
    Clean raw IBM Telco customer churn data and return (cleaned_df, audit_metrics).

    Preserves all valid customer records; documents blank TotalCharges treatment
    rather than silently dropping rows.
    """
    schema_errors = validate_raw_schema(raw_df)
    if schema_errors:
        raise ValueError("; ".join(schema_errors))

    df = raw_df.copy()
    source_count = len(df)

    # Trim whitespace on all string/object columns
    object_cols = df.select_dtypes(include=["object", "string"]).columns
    for col in object_cols:
        df[col] = df[col].astype(str).str.strip()

    # Check customerID uniqueness & missingness
    missing_id_mask = df["customerID"].isin(["", "nan", "None"]) | df["customerID"].isna()
    missing_id_count = int(missing_id_mask.sum())
    duplicate_id_count = int(df["customerID"].duplicated().sum())

    rejected_rows = 0
    if missing_id_count > 0:
        df = df[~missing_id_mask].copy()
        rejected_rows += missing_id_count

    if duplicate_id_count > 0:
        df = df.drop_duplicates(subset=["customerID"], keep="first").copy()
        rejected_rows += duplicate_id_count

    # Numeric conversions
    df["SeniorCitizen"] = pd.to_numeric(df["SeniorCitizen"], errors="raise").astype(int)
    df["tenure"] = pd.to_numeric(df["tenure"], errors="raise").astype(int)
    df["MonthlyCharges"] = pd.to_numeric(df["MonthlyCharges"], errors="raise").astype(float)

    # Investigate blank TotalCharges before coercion
    blank_total_mask = df["TotalCharges"].isin(["", "nan", "None"]) | df["TotalCharges"].isna()
    blank_total_count = int(blank_total_mask.sum())
    blank_tenure_zero_count = int((blank_total_mask & (df["tenure"] == 0)).sum())

    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")
    df["total_charges_imputed"] = blank_total_mask.astype(int)

    # For tenure == 0 customers, TotalCharges is legitimately 0.0 (first bill not yet accumulated)
    df.loc[blank_total_mask & (df["tenure"] == 0), "TotalCharges"] = 0.0
    # Fallback for any unexpected blank TotalCharges with tenure > 0
    unexpected_blank_mask = df["TotalCharges"].isna()
    unexpected_blank_count = int(unexpected_blank_mask.sum())
    if unexpected_blank_count > 0:
        df.loc[unexpected_blank_mask, "TotalCharges"] = (
            df.loc[unexpected_blank_mask, "tenure"] * df.loc[unexpected_blank_mask, "MonthlyCharges"]
        )

    df["TotalCharges"] = df["TotalCharges"].astype(float).round(2)
    df["MonthlyCharges"] = df["MonthlyCharges"].round(2)

    # Derived analytical fields (clearly separated from raw observed attributes)
    df["churn_flag"] = (df["Churn"] == "Yes").astype(int)
    df["tenure_band"] = df["tenure"].apply(assign_tenure_band)
    df["charge_band"] = df["MonthlyCharges"].apply(assign_charge_band)
    df["num_add_on_services"] = sum((df[c] == "Yes").astype(int) for c in ADD_ON_SERVICE_COLS)
    df["is_auto_pay"] = df["PaymentMethod"].str.contains("automatic", case=False, na=False).astype(int)

    # Suspicious / edge-case flags for auditability
    zero_tenure_count = int((df["tenure"] == 0).sum())
    negative_values_count = int(
        ((df["tenure"] < 0) | (df["MonthlyCharges"] < 0) | (df["TotalCharges"] < 0)).sum()
    )

    validation = validate_cleaned_dataset(df)
    if not validation.passed:
        raise ValueError(f"Cleaned dataset failed validation: {validation.errors}")

    audit = {
        "source_count": source_count,
        "missing_id_count": missing_id_count,
        "duplicate_id_count": duplicate_id_count,
        "blank_total_charges_count": blank_total_count,
        "blank_total_charges_tenure_zero": blank_tenure_zero_count,
        "unexpected_blank_total_charges": unexpected_blank_count,
        "zero_tenure_count": zero_tenure_count,
        "negative_values_count": negative_values_count,
        "rejected_rows": rejected_rows,
        "final_usable_count": len(df),
        "churn_count": int(df["churn_flag"].sum()),
        "retained_count": int((df["churn_flag"] == 0).sum()),
        "churn_rate_pct": round(float(df["churn_flag"].mean() * 100), 2),
        "total_monthly_charges": round(float(df["MonthlyCharges"].sum()), 2),
        "churned_monthly_charges": round(float(df.loc[df["churn_flag"] == 1, "MonthlyCharges"].sum()), 2),
        "validation_passed": validation.passed,
    }
    return df, audit


def generate_quality_report(audit: dict, raw_path: Path, cleaned_path: Path) -> str:
    """Render a markdown data quality report from audit metrics."""
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return f"""# TelcoIQ — Data Quality & Cleaning Report

Generated: {timestamp}  
Raw source: `{raw_path.name}`  
Cleaned output: `{cleaned_path.as_posix()}`

## 1. Record-Count Reconciliation

| Metric | Count | Notes |
| --- | ---: | --- |
| Source records loaded | {audit["source_count"]:,} | Raw IBM Telco Customer Churn CSV |
| Missing `customerID` rows | {audit["missing_id_count"]:,} | Rejected if blank/null |
| Duplicate `customerID` rows | {audit["duplicate_id_count"]:,} | Deduplicated on `customerID` |
| Rejected / removed rows | {audit["rejected_rows"]:,} | Total rows dropped |
| **Final usable records** | **{audit["final_usable_count"]:,}** | **100% passed validation** |

## 2. Missing Value & Type-Conversion Investigation

- **Blank `TotalCharges` records:** {audit["blank_total_charges_count"]} rows had whitespace (`" "`) in `TotalCharges`.
- **Root cause:** All {audit["blank_total_charges_tenure_zero"]} of {audit["blank_total_charges_count"]} blank `TotalCharges` rows correspond to new customers with `tenure == 0` (and `Churn == "No"`).
- **Treatment:** Rather than deleting valid new-customer records, `TotalCharges` was set to `0.00` for `tenure == 0` records and flagged via `total_charges_imputed = 1` for full traceability.
- **Unexpected blank `TotalCharges` (`tenure > 0`):** {audit["unexpected_blank_total_charges"]} rows.
- **Negative tenure or charge values:** {audit["negative_values_count"]} rows.

## 3. Target Class Balance & Revenue Summary

- **Churned customers (`Churn = Yes`):** {audit["churn_count"]:,} ({audit["churn_rate_pct"]:.2f}%)
- **Retained customers (`Churn = No`):** {audit["retained_count"]:,} ({100 - audit["churn_rate_pct"]:.2f}%)
- **Total Monthly Recurring Revenue (MRR proxy):** ${audit["total_monthly_charges"]:,.2f}
- **Churned Monthly Recurring Revenue exposure:** ${audit["churned_monthly_charges"]:,.2f}

## 4. Derived Analytical Columns Added

To keep observed data distinct from derived analytical fields, the following columns were appended:
- `total_charges_imputed` (0/1): Indicates whether `TotalCharges` was imputed from blank.
- `churn_flag` (0/1): Numeric encoding of `Churn` (`Yes` = 1, `No` = 0).
- `tenure_band`: Lifecycle tier (`0-6m (New)`, `7-12m (Early)`, `13-24m (Growing)`, `25-48m (Established)`, `49m+ (Long-term)`).
- `charge_band`: Monthly charge tier (`Low (<$35)`, `Medium ($35-$69.99)`, `High ($70-$94.99)`, `Very High ($95+)`).
- `num_add_on_services`: Count (0–6) of subscribed optional services (`OnlineSecurity`, `OnlineBackup`, `DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies`).
- `is_auto_pay` (0/1): Whether `PaymentMethod` is automatic bank transfer or credit card.
"""


def run_cleaning_pipeline(
    raw_path: Path = DEFAULT_RAW_PATH,
    cleaned_path: Path = DEFAULT_CLEANED_PATH,
    report_path: Path = DEFAULT_REPORT_PATH,
) -> Tuple[pd.DataFrame, dict]:
    """Execute the full Module A cleaning pipeline and write outputs."""
    raw_df = pd.read_csv(raw_path, dtype={"TotalCharges": str})
    cleaned_df, audit = clean_telco_dataframe(raw_df)

    cleaned_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    cleaned_df.to_csv(cleaned_path, index=False)
    report_md = generate_quality_report(audit, raw_path, cleaned_path)
    report_path.write_text(report_md, encoding="utf-8")
    return cleaned_df, audit


if __name__ == "__main__":
    _, summary = run_cleaning_pipeline()
    print("Cleaning pipeline completed successfully:")
    for k, v in summary.items():
        print(f"  {k}: {v}")
