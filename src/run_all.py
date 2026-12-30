"""End-to-end TelcoIQ analytical pipeline runner (Modules A, B, D, E, F)."""

from __future__ import annotations

from src.business.retention_roi import run_scenario_grid
from src.data_processing.clean_data import run_cleaning_pipeline
from src.features.eda_stats import run_eda_pipeline
from src.features.segmentation import run_segmentation
from src.models.train_churn import train_and_evaluate_models


def main() -> None:
    print("=== [1/5] Module A: Data Cleaning & Validation ===")
    _, audit = run_cleaning_pipeline()
    print(f"Usable records: {audit['final_usable_count']:,} | Churn rate: {audit['churn_rate_pct']}%")

    print("\n=== [2/5] Module B: Exploratory & Statistical Analysis ===")
    run_eda_pipeline()
    print("EDA report and charts saved under reports/.")

    print("\n=== [3/5] Module D: Customer Segmentation ===")
    _, seg_info = run_segmentation()
    print(f"K-Means silhouette score: {seg_info['silhouette_score']}")

    print("\n=== [4/5] Module E: Predictive Churn Modelling ===")
    _, model_res = train_and_evaluate_models()
    print(f"Selected model: {model_res['selected_model']}")

    print("\n=== [5/5] Module F: Retention ROI & Budget Simulator ===")
    grid = run_scenario_grid()
    print(f"Simulated {len(grid)} budget/save-rate scenarios.")
    print("\nPipeline complete.")


if __name__ == "__main__":
    main()
