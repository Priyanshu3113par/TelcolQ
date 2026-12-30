"""Retention ROI & Budget-Constrained Prioritisation Simulator (Module F)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SCORES_PATH = PROJECT_ROOT / "data" / "processed" / "customer_risk_scores.csv"
DEFAULT_SCENARIOS_CSV = PROJECT_ROOT / "reports" / "retention_scenarios.csv"
DEFAULT_ROI_REPORT = PROJECT_ROOT / "reports" / "retention_roi_report.md"


@dataclass(frozen=True)
class SimulationParams:
    """Explicit business assumptions for a retention campaign scenario."""

    budget: float
    campaign_cost_per_customer: float
    save_rate: float
    horizon_months: int = 12
    contribution_factor: float = 1.0  # 1.0 = Gross Revenue Proxy; <1.0 = Illustrative Contribution
    min_churn_prob: float = 0.0
    only_positive_net_benefit: bool = True


@dataclass
class SimulationResult:
    """Structured financial and operational outputs of a retention simulation."""

    customers_selected: int
    expected_customers_retained: float
    campaign_expenditure: float
    estimated_value_protected: float
    value_label: str
    expected_net_benefit: float
    roi_pct: float
    break_even_save_rate: float | None


def simulate_retention_campaign(
    customers_df: pd.DataFrame,
    params: SimulationParams,
) -> Tuple[SimulationResult, pd.DataFrame]:
    """
    Simulate budget-constrained customer targeting and retention economics.

    Ranks eligible customers by expected incremental benefit E_i = p_i * s * V_i,
    where V_i = MonthlyCharges_i * horizon_months * contribution_factor, and selects
    up to floor(budget / campaign_cost_per_customer) customers within budget.
    """
    if params.budget < 0:
        raise ValueError("Budget cannot be negative.")
    if params.campaign_cost_per_customer < 0:
        raise ValueError("Campaign cost per customer cannot be negative.")
    if not 0.0 <= params.save_rate <= 1.0:
        raise ValueError("Save rate must be between 0.0 and 1.0.")
    if params.horizon_months <= 0:
        raise ValueError("Horizon months must be positive.")
    if not 0.0 < params.contribution_factor <= 1.0:
        raise ValueError("Contribution factor must be in (0.0, 1.0].")

    value_label = (
        "Revenue Proxy (Gross MRR)"
        if params.contribution_factor == 1.0
        else f"Illustrative Contribution ({params.contribution_factor*100:.0f}% margin)"
    )

    if params.budget == 0 or params.campaign_cost_per_customer == 0:
        max_targetable = 0 if params.budget == 0 else len(customers_df)
    else:
        max_targetable = int(params.budget // params.campaign_cost_per_customer)

    if max_targetable == 0 or len(customers_df) == 0:
        empty_df = customers_df.iloc[0:0].copy()
        return (
            SimulationResult(
                customers_selected=0,
                expected_customers_retained=0.0,
                campaign_expenditure=0.0,
                estimated_value_protected=0.0,
                value_label=value_label,
                expected_net_benefit=0.0,
                roi_pct=0.0,
                break_even_save_rate=None,
            ),
            empty_df,
        )

    df = customers_df.copy()
    df = df[df["churn_probability"] >= params.min_churn_prob].copy()

    df["horizon_value"] = df["MonthlyCharges"] * params.horizon_months * params.contribution_factor
    df["expected_benefit"] = df["churn_probability"] * params.save_rate * df["horizon_value"]
    df["expected_net_benefit"] = df["expected_benefit"] - params.campaign_cost_per_customer

    if params.only_positive_net_benefit:
        df = df[df["expected_net_benefit"] > 0].copy()

    df = df.sort_values(by="expected_benefit", ascending=False)
    selected = df.head(max_targetable).copy()

    n_selected = len(selected)
    if n_selected == 0:
        return (
            SimulationResult(
                customers_selected=0,
                expected_customers_retained=0.0,
                campaign_expenditure=0.0,
                estimated_value_protected=0.0,
                value_label=value_label,
                expected_net_benefit=0.0,
                roi_pct=0.0,
                break_even_save_rate=None,
            ),
            selected,
        )

    expenditure = round(float(n_selected * params.campaign_cost_per_customer), 2)
    expected_retained = round(float((selected["churn_probability"] * params.save_rate).sum()), 2)
    value_protected = round(float(selected["expected_benefit"].sum()), 2)
    net_benefit = round(value_protected - expenditure, 2)
    roi_pct = round((net_benefit / expenditure) * 100, 2) if expenditure > 0 else 0.0

    # Break-even save rate s*: expenditure / sum(p_i * V_i)
    max_possible_value = float((selected["churn_probability"] * selected["horizon_value"]).sum())
    break_even_s = round(expenditure / max_possible_value, 4) if max_possible_value > 0 else None

    return (
        SimulationResult(
            customers_selected=n_selected,
            expected_customers_retained=expected_retained,
            campaign_expenditure=expenditure,
            estimated_value_protected=value_protected,
            value_label=value_label,
            expected_net_benefit=net_benefit,
            roi_pct=roi_pct,
            break_even_save_rate=break_even_s,
        ),
        selected,
    )


def run_scenario_grid(
    scores_path: Path = DEFAULT_SCORES_PATH,
    scenarios_csv: Path = DEFAULT_SCENARIOS_CSV,
    report_path: Path = DEFAULT_ROI_REPORT,
) -> pd.DataFrame:
    """Run a sensitivity grid across budgets and save-rate assumptions."""
    df = pd.read_csv(scores_path)
    # Focus on active/test or full scored base; document clearly as full scored portfolio
    budgets = [10000.0, 25000.0, 50000.0, 100000.0]
    save_rates = [0.10, 0.20, 0.30]
    cost_per_cust = 50.0
    horizon = 12
    contrib_factor = 1.0  # Explicitly labelled Revenue Proxy

    records = []
    for b in budgets:
        for s in save_rates:
            params = SimulationParams(
                budget=b,
                campaign_cost_per_customer=cost_per_cust,
                save_rate=s,
                horizon_months=horizon,
                contribution_factor=contrib_factor,
                only_positive_net_benefit=True,
            )
            res, _ = simulate_retention_campaign(df, params)
            records.append(
                {
                    "budget": b,
                    "cost_per_customer": cost_per_cust,
                    "assumed_save_rate": s,
                    "horizon_months": horizon,
                    "value_basis": res.value_label,
                    "customers_selected": res.customers_selected,
                    "expected_retained": res.expected_customers_retained,
                    "campaign_expenditure": res.campaign_expenditure,
                    "estimated_value_protected": res.estimated_value_protected,
                    "expected_net_benefit": res.expected_net_benefit,
                    "roi_pct": res.roi_pct,
                    "break_even_save_rate": res.break_even_save_rate,
                }
            )

    grid_df = pd.DataFrame(records)
    scenarios_csv.parent.mkdir(parents=True, exist_ok=True)
    grid_df.to_csv(scenarios_csv, index=False)

    table_rows = "\n".join(
        f"| ${r['budget']:,.0f} | {r['assumed_save_rate']*100:.0f}% | {r['customers_selected']:,} | "
        f"{r['expected_retained']:.1f} | ${r['campaign_expenditure']:,.0f} | "
        f"${r['estimated_value_protected']:,.0f} | ${r['expected_net_benefit']:,.0f} | "
        f"{r['roi_pct']:.1f}% | {r['break_even_save_rate']*100:.2f}% |"
        for r in records
        if r["break_even_save_rate"] is not None
    )

    report_md = f"""# TelcoIQ — Retention ROI & Budget Simulation Report

## Assumptions & Financial Integrity Disclosures

- **Calculation Horizon:** {horizon} months
- **Campaign Cost per Targeted Customer:** ${cost_per_cust:.2f}
- **Value Basis:** **Revenue Proxy (Gross MonthlyCharges × {horizon} months)** — *not* verified profit or contribution margin.
- **Hypothetical Save Rate:** The IBM Telco dataset contains no retention campaign outcomes; save rates (10%, 20%, 30%) are illustrative assumptions.
- **Risk vs. Persuadability:** Churn probability estimates attrition risk, not campaign uplift. Real-world deployment requires A/B testing to measure causal save rates.

## Scenario Sensitivity Grid

| Budget | Assumed Save Rate | Selected Customers | Expected Retained | Expenditure | Est. Revenue Protected (Proxy) | Expected Net Benefit | ROI (%) | Break-Even Save Rate |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
{table_rows}
"""
    report_path.write_text(report_md, encoding="utf-8")
    return grid_df


if __name__ == "__main__":
    grid = run_scenario_grid()
    print(grid.to_string(index=False))
