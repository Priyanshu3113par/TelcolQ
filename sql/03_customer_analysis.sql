-- =============================================================================
-- TelcoIQ: Module C - Customer & Service Portfolio Analysis
-- File: sql/03_customer_analysis.sql
-- Queries: Q1 (Overall KPIs), Q8 (Demographics), Q9 (Multiple Services)
-- =============================================================================

USE telcoiq;

-- Query 1: Overall customer count and churn rate
-- Business Question: What is the overall customer base size, churn volume, and
--                    monthly recurring revenue exposure?
-- Logic: Aggregate total customers, churned customers, churn rate %, and MRR.
-- Interpretation: Establishes the baseline KPIs used to validate Power BI cards.
SELECT
    COUNT(*)                                                AS total_customers,
    SUM(churn_flag)                                         AS churned_customers,
    ROUND(AVG(churn_flag) * 100, 2)                         AS overall_churn_rate_pct,
    ROUND(AVG(MonthlyCharges), 2)                           AS avg_monthly_charges,
    ROUND(SUM(MonthlyCharges), 2)                           AS total_mrr_proxy,
    ROUND(SUM(CASE WHEN churn_flag = 1 THEN MonthlyCharges ELSE 0 END), 2)
                                                            AS churned_mrr_exposure
FROM customers;

-- Query 8: Customer distribution by demographic attributes
-- Business Question: How is the customer base distributed across senior status,
--                    partner status, and dependents, and how does churn vary?
-- Logic: Group by SeniorCitizen, Partner, and Dependents with sample sizes.
-- Interpretation: Highlights whether single/senior/no-dependent households have
--                 higher observed churn rates.
SELECT
    SeniorCitizen,
    Partner,
    Dependents,
    COUNT(*)                                                AS customer_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM customers), 2)
                                                            AS share_of_base_pct,
    SUM(churn_flag)                                         AS churned_customers,
    ROUND(AVG(churn_flag) * 100, 2)                         AS churn_rate_pct
FROM customers
GROUP BY SeniorCitizen, Partner, Dependents
ORDER BY churn_rate_pct DESC;

-- Query 9: Customers with multiple subscribed services
-- Business Question: Does having more add-on services associate with lower churn?
-- Logic: Group by num_add_on_services (0-6) and filter to segments >= 50 rows.
-- Interpretation: Tests whether deeper service bundling correlates with retention.
SELECT
    num_add_on_services,
    COUNT(*)                                                AS customer_count,
    SUM(churn_flag)                                         AS churned_customers,
    ROUND(AVG(churn_flag) * 100, 2)                         AS churn_rate_pct,
    ROUND(AVG(MonthlyCharges), 2)                           AS avg_monthly_charges
FROM customers
GROUP BY num_add_on_services
HAVING COUNT(*) >= 50
ORDER BY num_add_on_services ASC;
