-- =============================================================================
-- TelcoIQ: Module C - Churn Pattern Analysis
-- File: sql/04_churn_analysis.sql
-- Queries: Q2 (Contract), Q3 (Internet), Q4 (Payment), Q5 (Tenure Bands),
--          Q6 (Avg Monthly Charges), Q15 (Churned vs Retained Comparison)
-- =============================================================================

USE telcoiq;

-- Query 2: Churn rate by contract type
-- Business Question: How strongly does contract commitment associate with churn?
-- Logic: Group by Contract with customer count, churned count, and churn rate.
-- Interpretation: Month-to-month contracts typically exhibit far higher churn
--                 than 1-year or 2-year commitments.
SELECT
    Contract,
    COUNT(*)                                                AS customer_count,
    SUM(churn_flag)                                         AS churned_customers,
    ROUND(AVG(churn_flag) * 100, 2)                         AS churn_rate_pct,
    ROUND(SUM(CASE WHEN churn_flag = 1 THEN MonthlyCharges ELSE 0 END), 2)
                                                            AS churned_mrr_exposure
FROM customers
GROUP BY Contract
ORDER BY churn_rate_pct DESC;

-- Query 3: Churn rate by internet service
-- Business Question: Which internet service tier has the highest churn rate?
-- Logic: Group by InternetService and compute churn rate and average charges.
-- Interpretation: Compares Fiber optic, DSL, and No internet service cohorts.
SELECT
    InternetService,
    COUNT(*)                                                AS customer_count,
    SUM(churn_flag)                                         AS churned_customers,
    ROUND(AVG(churn_flag) * 100, 2)                         AS churn_rate_pct,
    ROUND(AVG(MonthlyCharges), 2)                           AS avg_monthly_charges
FROM customers
GROUP BY InternetService
ORDER BY churn_rate_pct DESC;

-- Query 4: Churn rate by payment method
-- Business Question: Are manual payment methods associated with higher churn?
-- Logic: Group by PaymentMethod and flag automatic vs manual billing.
-- Interpretation: Electronic check users often show elevated churn compared
--                 to automatic bank transfer or credit card customers.
SELECT
    PaymentMethod,
    MAX(is_auto_pay)                                        AS is_auto_pay,
    COUNT(*)                                                AS customer_count,
    SUM(churn_flag)                                         AS churned_customers,
    ROUND(AVG(churn_flag) * 100, 2)                         AS churn_rate_pct
FROM customers
GROUP BY PaymentMethod
ORDER BY churn_rate_pct DESC;

-- Query 5: Churn by tenure bands
-- Business Question: At what stage of the customer lifecycle is churn highest?
-- Logic: Group by derived tenure_band and sort chronologically.
-- Interpretation: Quantifies early-lifecycle attrition (0-6m) vs long-term loyalty.
SELECT
    tenure_band,
    COUNT(*)                                                AS customer_count,
    SUM(churn_flag)                                         AS churned_customers,
    ROUND(AVG(churn_flag) * 100, 2)                         AS churn_rate_pct,
    ROUND(AVG(MonthlyCharges), 2)                           AS avg_monthly_charges
FROM customers
GROUP BY tenure_band
ORDER BY
    CASE tenure_band
        WHEN '0-6m (New)' THEN 1
        WHEN '7-12m (Early)' THEN 2
        WHEN '13-24m (Growing)' THEN 3
        WHEN '25-48m (Established)' THEN 4
        ELSE 5
    END;

-- Query 6: Average monthly charges by churn status
-- Business Question: Do churned customers pay more per month on average?
-- Logic: Group by Churn status and compute mean, min, and max MonthlyCharges.
-- Interpretation: Shows whether higher monthly bills correlate with attrition.
SELECT
    Churn,
    COUNT(*)                                                AS customer_count,
    ROUND(AVG(MonthlyCharges), 2)                           AS avg_monthly_charges,
    ROUND(MIN(MonthlyCharges), 2)                           AS min_monthly_charges,
    ROUND(MAX(MonthlyCharges), 2)                           AS max_monthly_charges,
    ROUND(AVG(tenure), 1)                                   AS avg_tenure_months
FROM customers
GROUP BY Churn;

-- Query 15: Comparison of churned and retained customers (self-join / CTE)
-- Business Question: How do churned and retained cohorts compare side-by-side
--                    across tenure, charges, and service adoption?
-- Logic: Aggregate cohort metrics in a CTE and join churned vs retained rows.
-- Interpretation: Provides a clean executive comparison table for reporting.
WITH cohort_stats AS (
    SELECT
        Churn,
        COUNT(*)                                            AS customer_count,
        ROUND(AVG(tenure), 2)                               AS avg_tenure,
        ROUND(AVG(MonthlyCharges), 2)                       AS avg_monthly_charges,
        ROUND(AVG(TotalCharges), 2)                         AS avg_total_charges,
        ROUND(AVG(num_add_on_services), 2)                  AS avg_add_ons,
        ROUND(AVG(is_auto_pay) * 100, 2)                    AS auto_pay_pct
    FROM customers
    GROUP BY Churn
)
SELECT
    c.customer_count                                        AS churned_count,
    r.customer_count                                        AS retained_count,
    c.avg_tenure                                            AS churned_avg_tenure,
    r.avg_tenure                                            AS retained_avg_tenure,
    c.avg_monthly_charges                                   AS churned_avg_mrr,
    r.avg_monthly_charges                                   AS retained_avg_mrr,
    c.avg_add_ons                                           AS churned_avg_add_ons,
    r.avg_add_ons                                           AS retained_avg_add_ons,
    c.auto_pay_pct                                          AS churned_auto_pay_pct,
    r.auto_pay_pct                                          AS retained_auto_pay_pct
FROM cohort_stats c
JOIN cohort_stats r
  ON c.Churn = 'Yes' AND r.Churn = 'No';
