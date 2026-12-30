"""Tests for Module A: Data cleaning and validation."""

import pandas as pd

from src.data_processing.clean_data import clean_telco_dataframe
from src.data_processing.validate_data import validate_cleaned_dataset


def _sample_raw_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "customerID": "0001-AAAA",
                "gender": "Female",
                "SeniorCitizen": 0,
                "Partner": "Yes",
                "Dependents": "No",
                "tenure": 0,
                "PhoneService": "Yes",
                "MultipleLines": "No",
                "InternetService": "DSL",
                "OnlineSecurity": "Yes",
                "OnlineBackup": "No",
                "DeviceProtection": "No",
                "TechSupport": "No",
                "StreamingTV": "No",
                "StreamingMovies": "No",
                "Contract": "Two year",
                "PaperlessBilling": "No",
                "PaymentMethod": "Mailed check",
                "MonthlyCharges": 25.50,
                "TotalCharges": " ",
                "Churn": "No",
            },
            {
                "customerID": "0002-BBBB",
                "gender": "Male",
                "SeniorCitizen": 1,
                "Partner": "No",
                "Dependents": "No",
                "tenure": 3,
                "PhoneService": "Yes",
                "MultipleLines": "Yes",
                "InternetService": "Fiber optic",
                "OnlineSecurity": "No",
                "OnlineBackup": "No",
                "DeviceProtection": "No",
                "TechSupport": "No",
                "StreamingTV": "Yes",
                "StreamingMovies": "Yes",
                "Contract": "Month-to-month",
                "PaperlessBilling": "Yes",
                "PaymentMethod": "Electronic check",
                "MonthlyCharges": 95.00,
                "TotalCharges": "285.0",
                "Churn": "Yes",
            },
        ]
    )


def test_blank_total_charges_with_zero_tenure_is_preserved():
    raw = _sample_raw_df()
    cleaned, audit = clean_telco_dataframe(raw)

    assert len(cleaned) == 2
    assert audit["blank_total_charges_count"] == 1
    assert audit["blank_total_charges_tenure_zero"] == 1
    assert cleaned.loc[cleaned["customerID"] == "0001-AAAA", "TotalCharges"].iloc[0] == 0.0
    assert cleaned.loc[cleaned["customerID"] == "0001-AAAA", "total_charges_imputed"].iloc[0] == 1


def test_validation_passes_and_derived_columns_exist():
    raw = _sample_raw_df()
    cleaned, _ = clean_telco_dataframe(raw)
    res = validate_cleaned_dataset(cleaned)

    assert res.passed
    assert res.duplicate_ids == 0
    assert res.negative_charges_count == 0
    assert set(["churn_flag", "tenure_band", "charge_band", "num_add_on_services", "is_auto_pay"]).issubset(
        cleaned.columns
    )


def test_duplicate_customer_ids_are_deduplicated():
    raw = _sample_raw_df()
    dup = pd.concat([raw, raw.iloc[[0]]], ignore_index=True)
    cleaned, audit = clean_telco_dataframe(dup)

    assert audit["source_count"] == 3
    assert audit["duplicate_id_count"] == 1
    assert len(cleaned) == 2
