-- =============================================================================
-- TelcoIQ: Module C - Customer Segmentation & Window Rankings
-- File: sql/05_customer_segmentation.sql
-- Queries: Q7 (High Monthly-Charge Segments), Q13 (CTE Segmentation),
--          Q14 (Window-Function Customer Rankings)
-- =============================================================================

USE telcoiq;

-- Query 7: High monthly-charge customer segments
-- Business Question: Which charge bands carry the largest churned revenue exposure?
-- Logic: Group by charge_band and compute churn rate + churned MRR.
-- Interpretation: Identifies whether high-spend tiers drive disproportionate MRR loss.
SELECT
    charge_band,
    COUNT(*)                                                AS customer_count,
    SUM(churn_flag)                                         AS churned_customers,
    ROUND(AVG(churn_flag) * 100, 2)                         AS churn_rate_pct,
    ROUND(SUM(MonthlyCharges), 2)                           AS total_mrr,
    ROUND(SUM(CASE WHEN churn_flag = 1 THEN MonthlyCharges ELSE 0 END), 2)
                                                            AS churned_mrr
FROM customers
GROUP BY charge_band
ORDER BY churned_mrr DESC;

-- Query 13: CTE-based customer segmentation (rule-based, zero target leakage)
-- Business Question: How do descriptive lifecycle & spend segments perform?
-- Logic: Use a CTE to assign transparent business segments based strictly on
--        tenure, MonthlyCharges, and Contract (no Churn label used in rules).
-- Interpretation: Evaluates observed churn and MRR across actionable segments.
WITH segmented_customers AS (
    SELECT
        customerID,
        Contract,
        tenure,
        MonthlyCharges,
        churn_flag,
        CASE
            WHEN tenure <= 12 AND MonthlyCharges >= 70 THEN 'New High-Spend'
            WHEN tenure <= 12 THEN 'New Standard'
            WHEN tenure > 36 AND MonthlyCharges >= 70 THEN 'Long-Term High-Spend'
            WHEN tenure > 36 THEN 'Long-Term Standard'
            ELSE 'Established Mid-Tenure'
        END AS business_segment
    FROM customers
)
SELECT
    business_segment,
    COUNT(*)                                                AS customer_count,
    SUM(churn_flag)                                         AS churned_customers,
    ROUND(AVG(churn_flag) * 100, 2)                         AS churn_rate_pct,
    ROUND(AVG(MonthlyCharges), 2)                           AS avg_monthly_charges,
    ROUND(SUM(CASE WHEN churn_flag = 1 THEN MonthlyCharges ELSE 0 END), 2)
                                                            AS churned_mrr_exposure
FROM segmented_customers
GROUP BY business_segment
ORDER BY churn_rate_pct DESC;

-- Query 14: Window-function-based customer rankings
-- Business Question: Which customers are the top spenders within each contract
--                    tier, and how do they rank overall by MonthlyCharges?
-- Logic: Apply DENSE_RANK() partitioned by Contract and NTILE(4) spend quartiles.
-- Interpretation: Supports high-value account inspection without target leakage.
WITH ranked_customers AS (
    SELECT
        customerID,
        Contract,
        tenure,
        MonthlyCharges,
        DENSE_RANK() OVER (
            PARTITION BY Contract
            ORDER BY MonthlyCharges DESC, tenure DESC
        ) AS contract_spend_rank,
        NTILE(4) OVER (ORDER BY MonthlyCharges DESC) AS mrr_quartile
    FROM customers
)
SELECT
    customerID,
    Contract,
    tenure,
    MonthlyCharges,
    contract_spend_rank,
    mrr_quartile
FROM ranked_customers
WHERE contract_spend_rank <= 5
ORDER BY Contract, contract_spend_rank;
