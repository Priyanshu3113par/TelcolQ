"""Tests for Module F: Retention ROI & budget-constrained simulator."""

import pandas as pd
import pytest

from src.business.retention_roi import SimulationParams, simulate_retention_campaign


def _sample_scored_customers() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"customerID": "C1", "MonthlyCharges": 100.0, "churn_probability": 0.80},
            {"customerID": "C2", "MonthlyCharges": 80.0, "churn_probability": 0.50},
            {"customerID": "C3", "MonthlyCharges": 20.0, "churn_probability": 0.10},
        ]
    )


def test_zero_budget_selects_zero_customers():
    df = _sample_scored_customers()
    params = SimulationParams(budget=0.0, campaign_cost_per_customer=50.0, save_rate=0.25)
    res, selected = simulate_retention_campaign(df, params)

    assert res.customers_selected == 0
    assert len(selected) == 0
    assert res.campaign_expenditure == 0.0
    assert res.expected_net_benefit == 0.0
    assert res.roi_pct == 0.0


def test_zero_save_rate_with_positive_benefit_filter_selects_zero():
    df = _sample_scored_customers()
    params = SimulationParams(
        budget=500.0, campaign_cost_per_customer=50.0, save_rate=0.0, only_positive_net_benefit=True
    )
    res, _ = simulate_retention_campaign(df, params)
    assert res.customers_selected == 0
    assert res.estimated_value_protected == 0.0


def test_hand_calculated_roi_and_budget_constraint():
    df = _sample_scored_customers()
    # Budget $100 with $50/customer -> max 2 customers (C1 and C2)
    # C1: p=0.80, s=0.25, V=100*12=1200 -> E = 0.80 * 0.25 * 1200 = 240.0
    # C2: p=0.50, s=0.25, V=80*12=960   -> E = 0.50 * 0.25 * 960  = 120.0
    # Total benefit = 360.0, cost = 100.0, net benefit = 260.0, ROI = 260.0%
    params = SimulationParams(
        budget=100.0,
        campaign_cost_per_customer=50.0,
        save_rate=0.25,
        horizon_months=12,
        contribution_factor=1.0,
        only_positive_net_benefit=True,
    )
    res, selected = simulate_retention_campaign(df, params)

    assert res.customers_selected == 2
    assert list(selected["customerID"]) == ["C1", "C2"]
    assert res.campaign_expenditure == pytest.approx(100.0)
    assert res.estimated_value_protected == pytest.approx(360.0)
    assert res.expected_net_benefit == pytest.approx(260.0)
    assert res.roi_pct == pytest.approx(260.0)
    assert res.campaign_expenditure <= params.budget


def test_campaign_cost_greater_than_benefit_excluded_when_filtered():
    df = pd.DataFrame([{"customerID": "LOW", "MonthlyCharges": 10.0, "churn_probability": 0.10}])
    # V = 120, E = 0.10 * 0.20 * 120 = 2.40 < cost 50.0
    params = SimulationParams(
        budget=100.0, campaign_cost_per_customer=50.0, save_rate=0.20, only_positive_net_benefit=True
    )
    res, _ = simulate_retention_campaign(df, params)
    assert res.customers_selected == 0
