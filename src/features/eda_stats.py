"""Exploratory & Statistical Analysis module (Module B)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CLEANED_PATH = PROJECT_ROOT / "data" / "processed" / "cleaned_customers.csv"
DEFAULT_FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"
DEFAULT_EDA_REPORT = PROJECT_ROOT / "reports" / "eda_statistical_findings.md"


def cramers_v(contingency_table: pd.DataFrame) -> float:
    """Compute bias-corrected Cramér's V effect size for a contingency table."""
    chi2 = stats.chi2_contingency(contingency_table)[0]
    n = contingency_table.sum().sum()
    if n <= 1:
        return 0.0
    r, k = contingency_table.shape
    phi2 = chi2 / n
    phi2corr = max(0.0, phi2 - ((k - 1) * (r - 1)) / (n - 1))
    rcorr = r - ((r - 1) ** 2) / (n - 1)
    kcorr = k - ((k - 1) ** 2) / (n - 1)
    denom = min(kcorr - 1, rcorr - 1)
    return float(np.sqrt(phi2corr / denom)) if denom > 0 else 0.0


def run_categorical_tests(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Run Chi-square tests of independence with Cramér's V effect size."""
    cat_cols = [
        "Contract",
        "InternetService",
        "PaymentMethod",
        "PaperlessBilling",
        "SeniorCitizen",
        "Partner",
        "Dependents",
        "tenure_band",
        "charge_band",
    ]
    results = []
    for col in cat_cols:
        ct = pd.crosstab(df[col], df["Churn"])
        chi2, p_val, dof, _ = stats.chi2_contingency(ct)
        v = cramers_v(ct)
        results.append(
            {
                "feature": col,
                "chi2": round(float(chi2), 2),
                "dof": int(dof),
                "p_value": float(p_val),
                "cramers_v": round(v, 4),
            }
        )
    return sorted(results, key=lambda x: x["cramers_v"], reverse=True)


def run_numeric_tests(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Run Mann-Whitney U tests and rank-biserial correlation for numeric features."""
    num_cols = ["tenure", "MonthlyCharges", "TotalCharges", "num_add_on_services"]
    churned = df[df["churn_flag"] == 1]
    retained = df[df["churn_flag"] == 0]

    results = []
    for col in num_cols:
        x = churned[col].values
        y = retained[col].values
        u_stat, p_val = stats.mannwhitneyu(x, y, alternative="two-sided")
        n1, n2 = len(x), len(y)
        # Rank-biserial correlation: r = 1 - (2U)/(n1*n2)
        rank_biserial = 1.0 - (2.0 * u_stat) / (n1 * n2)
        results.append(
            {
                "feature": col,
                "churned_median": round(float(np.median(x)), 2),
                "retained_median": round(float(np.median(y)), 2),
                "churned_mean": round(float(np.mean(x)), 2),
                "retained_mean": round(float(np.mean(y)), 2),
                "u_statistic": float(u_stat),
                "p_value": float(p_val),
                "rank_biserial_r": round(float(rank_biserial), 4),
            }
        )
    return results


def generate_eda_charts(df: pd.DataFrame, figures_dir: Path) -> None:
    """Create restrained, decision-focused EDA charts."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", palette="muted")

    # 1. Churn rate by Contract
    fig, ax = plt.subplots(figsize=(7, 4.2))
    order = ["Month-to-month", "One year", "Two year"]
    rates = df.groupby("Contract")["churn_flag"].agg(["mean", "count"]).reindex(order)
    bars = ax.bar(rates.index, rates["mean"] * 100, color=["#c0392b", "#2980b9", "#27ae60"])
    for bar, (_, row) in zip(bars, rates.iterrows()):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.0,
            f"{row['mean']*100:.1f}%\n(n={int(row['count']):,})",
            ha="center",
            va="bottom",
            fontsize=9,
        )
    ax.set_title("Churn Rate by Contract Type (with Sample Sizes)")
    ax.set_ylabel("Churn Rate (%)")
    ax.set_ylim(0, 52)
    plt.tight_layout()
    fig.savefig(figures_dir / "churn_by_contract.png", dpi=150)
    plt.close(fig)

    # 2. Churn rate by Tenure Band
    fig, ax = plt.subplots(figsize=(8, 4.2))
    t_order = [
        "0-6m (New)",
        "7-12m (Early)",
        "13-24m (Growing)",
        "25-48m (Established)",
        "49m+ (Long-term)",
    ]
    t_rates = df.groupby("tenure_band")["churn_flag"].agg(["mean", "count"]).reindex(t_order)
    bars = ax.bar(t_rates.index, t_rates["mean"] * 100, color="#34495e")
    for bar, (_, row) in zip(bars, t_rates.iterrows()):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.0,
            f"{row['mean']*100:.1f}%\n(n={int(row['count']):,})",
            ha="center",
            va="bottom",
            fontsize=8.5,
        )
    ax.set_title("Customer Churn Rate Declines Sharply with Tenure")
    ax.set_ylabel("Churn Rate (%)")
    ax.set_ylim(0, 62)
    plt.xticks(rotation=15)
    plt.tight_layout()
    fig.savefig(figures_dir / "churn_by_tenure_band.png", dpi=150)
    plt.close(fig)

    # 3. MonthlyCharges distribution by Churn status
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    sns.kdeplot(data=df[df["churn_flag"] == 0], x="MonthlyCharges", label="Retained", fill=True, alpha=0.35, ax=ax)
    sns.kdeplot(data=df[df["churn_flag"] == 1], x="MonthlyCharges", label="Churned", fill=True, alpha=0.35, color="#c0392b", ax=ax)
    ax.set_title("Monthly Charges Distribution: Churned vs. Retained Customers")
    ax.set_xlabel("Monthly Charges ($)")
    ax.legend()
    plt.tight_layout()
    fig.savefig(figures_dir / "monthly_charges_distribution.png", dpi=150)
    plt.close(fig)


def run_eda_pipeline(
    cleaned_path: Path = DEFAULT_CLEANED_PATH,
    figures_dir: Path = DEFAULT_FIGURES_DIR,
    report_path: Path = DEFAULT_EDA_REPORT,
) -> Dict[str, Any]:
    """Execute statistical tests, generate figures, and write EDA summary report."""
    df = pd.read_csv(cleaned_path)
    cat_results = run_categorical_tests(df)
    num_results = run_numeric_tests(df)
    generate_eda_charts(df, figures_dir)

    cat_rows = "\n".join(
        f"| {r['feature']} | {r['chi2']:.2f} | {r['dof']} | {r['p_value']:.2e} | {r['cramers_v']:.4f} |"
        for r in cat_results
    )
    num_rows = "\n".join(
        f"| {r['feature']} | {r['churned_median']:.2f} | {r['retained_median']:.2f} | "
        f"{r['p_value']:.2e} | {r['rank_biserial_r']:.4f} |"
        for r in num_results
    )

    report_md = f"""# TelcoIQ — Exploratory & Statistical Analysis Findings

> **Methodological Note:** All findings below reflect observational associations in cross-sectional historical data ($N = {len(df):,}$). They do **not** establish causal relationships.

## 1. Categorical Associations with Churn (Chi-Square & Cramér's V)

| Feature | Chi-Square | DoF | p-value | Cramér's V (Effect Size) |
| --- | ---: | ---: | ---: | ---: |
{cat_rows}

## 2. Numeric Comparisons: Churned vs. Retained (Mann-Whitney U)

| Feature | Churned Median | Retained Median | p-value | Rank-Biserial r |
| --- | ---: | ---: | ---: | ---: |
{num_rows}

## 3. Generated Visualisations

- `reports/figures/churn_by_contract.png`
- `reports/figures/churn_by_tenure_band.png`
- `reports/figures/monthly_charges_distribution.png`
"""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report_md, encoding="utf-8")
    return {"categorical": cat_results, "numeric": num_results}


if __name__ == "__main__":
    run_eda_pipeline()
    print("EDA & statistical analysis completed.")
