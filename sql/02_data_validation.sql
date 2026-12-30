-- =============================================================================
-- TelcoIQ: Module C - Data Validation & Reconciliation Queries
-- File: sql/02_data_validation.sql
-- Purpose: Verify record counts, primary key uniqueness, value ranges, and
--          reconcile SQL totals against the Python cleaning pipeline.
-- =============================================================================

USE telcoiq;

-- Validation 1: Total record count and unique customerID count
-- Business Question: Do all cleaned records load without duplicates or missing IDs?
-- Logic: Compare COUNT(*) vs COUNT(DISTINCT customerID) and check blank IDs.
-- Interpretation: Both counts must equal 7,043 and blank_id_count must be 0.
SELECT
    COUNT(*)                                                AS total_rows,
    COUNT(DISTINCT customerID)                              AS unique_customers,
    SUM(CASE WHEN customerID IS NULL OR TRIM(customerID) = '' THEN 1 ELSE 0 END)
                                                            AS blank_id_count
FROM customers;

-- Validation 2: Range and domain checks on numeric & target fields
-- Business Question: Are there any negative tenures/charges or invalid Churn labels?
-- Logic: Count violations using conditional aggregation.
-- Interpretation: All violation counts must be 0 before any analysis is trusted.
SELECT
    SUM(CASE WHEN tenure < 0 THEN 1 ELSE 0 END)             AS negative_tenure_rows,
    SUM(CASE WHEN MonthlyCharges < 0 THEN 1 ELSE 0 END)     AS negative_monthly_charges_rows,
    SUM(CASE WHEN TotalCharges < 0 THEN 1 ELSE 0 END)       AS negative_total_charges_rows,
    SUM(CASE WHEN Churn NOT IN ('Yes', 'No') THEN 1 ELSE 0 END)
                                                            AS invalid_churn_label_rows,
    SUM(total_charges_imputed)                              AS imputed_total_charges_rows
FROM customers;

-- Validation 3: Python-to-SQL reconciliation summary
-- Business Question: Do SQL churn counts and MonthlyCharges totals match Python?
-- Logic: Aggregate total customers, churned count, churn rate, and MRR proxy.
-- Interpretation: Compare directly against reports/data_quality_report.md.
SELECT
    COUNT(*)                                                AS total_customers,
    SUM(churn_flag)                                         AS churned_customers,
    SUM(CASE WHEN churn_flag = 0 THEN 1 ELSE 0 END)         AS retained_customers,
    ROUND(AVG(churn_flag) * 100, 2)                         AS churn_rate_pct,
    ROUND(SUM(MonthlyCharges), 2)                           AS total_monthly_charges,
    ROUND(SUM(CASE WHEN churn_flag = 1 THEN MonthlyCharges ELSE 0 END), 2)
                                                            AS churned_monthly_charges
FROM customers;
