-- =============================================================================
-- TelcoIQ: Module C - Business Insights & Revenue-at-Risk Rankings
-- File: sql/06_business_insights.sql
-- Queries: Q10 (Revenue-at-Risk by Segment), Q11 (Rank Contract Types),
--          Q12 (Rank Customer Segments by Monthly Charges)
-- =============================================================================

USE telcoiq;

-- Query 10: Revenue-at-risk estimate by segment (Contract x InternetService)
-- Business Question: Which Contract + InternetService combinations account for
--                    the largest share of churned monthly recurring revenue?
-- Logic: Group by Contract and InternetService, compute churned MRR and share %.
-- Interpretation: Pinpoints the highest-priority segments for retention review.
SELECT
    Contract,
    InternetService,
    COUNT(*)                                                AS customer_count,
    SUM(churn_flag)                                         AS churned_customers,
    ROUND(AVG(churn_flag) * 100, 2)                         AS churn_rate_pct,
    ROUND(SUM(CASE WHEN churn_flag = 1 THEN MonthlyCharges ELSE 0 END), 2)
                                                            AS churned_mrr_exposure,
    ROUND(
        SUM(CASE WHEN churn_flag = 1 THEN MonthlyCharges ELSE 0 END) * 100.0
        / NULLIF((SELECT SUM(MonthlyCharges) FROM customers WHERE churn_flag = 1), 0),
        2
    )                                                       AS pct_of_total_churned_mrr
FROM customers
GROUP BY Contract, InternetService
HAVING COUNT(*) >= 30
ORDER BY churned_mrr_exposure DESC;

-- Query 11: Rank contract types by churn rate
-- Business Question: How do contract types rank from highest to lowest churn?
-- Logic: Aggregate churn rate per Contract and apply RANK() window function.
-- Interpretation: Confirms contract length as a primary structural churn driver.
SELECT
    Contract,
    COUNT(*)                                                AS customer_count,
    ROUND(AVG(churn_flag) * 100, 2)                         AS churn_rate_pct,
    RANK() OVER (ORDER BY AVG(churn_flag) DESC)             AS churn_risk_rank
FROM customers
GROUP BY Contract;

-- Query 12: Rank customer segments by monthly charges
-- Business Question: Which tenure-by-contract segments generate the highest
--                    average and total monthly recurring revenue?
-- Logic: Aggregate MRR metrics by tenure_band and Contract, then rank with DENSE_RANK().
-- Interpretation: Balances churn risk against revenue concentration.
SELECT
    tenure_band,
    Contract,
    COUNT(*)                                                AS customer_count,
    ROUND(AVG(MonthlyCharges), 2)                           AS avg_monthly_charges,
    ROUND(SUM(MonthlyCharges), 2)                           AS total_mrr,
    DENSE_RANK() OVER (ORDER BY SUM(MonthlyCharges) DESC)   AS total_mrr_rank
FROM customers
GROUP BY tenure_band, Contract
ORDER BY total_mrr_rank ASC;
