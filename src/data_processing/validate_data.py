"""Data validation utilities for the TelcoIQ customer dataset."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd

EXPECTED_RAW_COLUMNS = [
    "customerID",
    "gender",
    "SeniorCitizen",
    "Partner",
    "Dependents",
    "tenure",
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
    "MonthlyCharges",
    "TotalCharges",
    "Churn",
]

ALLOWED_CHURN_LABELS = {"Yes", "No"}
ALLOWED_CONTRACTS = {"Month-to-month", "One year", "Two year"}
ALLOWED_INTERNET = {"DSL", "Fiber optic", "No"}


@dataclass
class ValidationResult:
    """Structured outcome of dataset validation checks."""

    passed: bool
    row_count: int
    duplicate_ids: int
    missing_ids: int
    missing_counts: dict[str, int] = field(default_factory=dict)
    invalid_churn_count: int = 0
    negative_tenure_count: int = 0
    negative_charges_count: int = 0
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Return validation summary as a plain dictionary."""
        return {
            "passed": self.passed,
            "row_count": self.row_count,
            "duplicate_ids": self.duplicate_ids,
            "missing_ids": self.missing_ids,
            "missing_counts": self.missing_counts,
            "invalid_churn_count": self.invalid_churn_count,
            "negative_tenure_count": self.negative_tenure_count,
            "negative_charges_count": self.negative_charges_count,
            "warnings": self.warnings,
            "errors": self.errors,
        }


def validate_raw_schema(df: pd.DataFrame) -> list[str]:
    """Verify that all expected raw columns are present."""
    missing_cols = [c for c in EXPECTED_RAW_COLUMNS if c not in df.columns]
    if missing_cols:
        return [f"Missing expected columns: {missing_cols}"]
    return []


def validate_cleaned_dataset(df: pd.DataFrame) -> ValidationResult:
    """Run integrity checks on the cleaned customer dataset."""
    errors: list[str] = []
    warnings: list[str] = []

    row_count = len(df)
    missing_ids = int(df["customerID"].isna().sum() + (df["customerID"].astype(str).str.strip() == "").sum())
    duplicate_ids = int(df["customerID"].duplicated().sum())

    if missing_ids > 0:
        errors.append(f"Found {missing_ids} missing/blank customerID values.")
    if duplicate_ids > 0:
        errors.append(f"Found {duplicate_ids} duplicate customerID values.")

    missing_counts = {col: int(df[col].isna().sum()) for col in df.columns if df[col].isna().any()}
    if missing_counts:
        errors.append(f"Unexpected null values remain: {missing_counts}")

    invalid_churn_count = int((~df["Churn"].isin(ALLOWED_CHURN_LABELS)).sum())
    if invalid_churn_count > 0:
        errors.append(f"Found {invalid_churn_count} invalid Churn labels.")

    negative_tenure_count = int((df["tenure"] < 0).sum())
    if negative_tenure_count > 0:
        errors.append(f"Found {negative_tenure_count} negative tenure values.")

    negative_charges_count = int(((df["MonthlyCharges"] < 0) | (df["TotalCharges"] < 0)).sum())
    if negative_charges_count > 0:
        errors.append(f"Found {negative_charges_count} negative charge values.")

    if not df["Contract"].isin(ALLOWED_CONTRACTS).all():
        warnings.append("Unexpected Contract category values detected.")
    if not df["InternetService"].isin(ALLOWED_INTERNET).all():
        warnings.append("Unexpected InternetService category values detected.")

    if "churn_flag" in df.columns:
        mismatch = int(((df["Churn"] == "Yes").astype(int) != df["churn_flag"]).sum())
        if mismatch > 0:
            errors.append(f"churn_flag does not match Churn label in {mismatch} rows.")

    return ValidationResult(
        passed=len(errors) == 0,
        row_count=row_count,
        duplicate_ids=duplicate_ids,
        missing_ids=missing_ids,
        missing_counts=missing_counts,
        invalid_churn_count=invalid_churn_count,
        negative_tenure_count=negative_tenure_count,
        negative_charges_count=negative_charges_count,
        warnings=warnings,
        errors=errors,
    )
