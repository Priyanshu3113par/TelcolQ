-- =============================================================================
-- TelcoIQ: Module C - Database Schema & Analytical Views
-- File: sql/01_database_schema.sql
-- Purpose: Repeatable creation of the telcoiq database, customers table, and
--          reusable analytical views for downstream BI and reporting.
-- =============================================================================

CREATE DATABASE IF NOT EXISTS telcoiq
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE telcoiq;

CREATE TABLE IF NOT EXISTS customers (
    -- Primary identifier
    customerID              VARCHAR(20)     NOT NULL,

    -- Observed demographic attributes
    gender                  VARCHAR(10)     NOT NULL,
    SeniorCitizen           TINYINT         NOT NULL,
    Partner                 VARCHAR(5)      NOT NULL,
    Dependents              VARCHAR(5)      NOT NULL,

    -- Observed lifecycle & service attributes
    tenure                  INT             NOT NULL,
    PhoneService            VARCHAR(5)      NOT NULL,
    MultipleLines           VARCHAR(25)     NOT NULL,
    InternetService         VARCHAR(20)     NOT NULL,
    OnlineSecurity          VARCHAR(25)     NOT NULL,
    OnlineBackup            VARCHAR(25)     NOT NULL,
    DeviceProtection        VARCHAR(25)     NOT NULL,
    TechSupport             VARCHAR(25)     NOT NULL,
    StreamingTV             VARCHAR(25)     NOT NULL,
    StreamingMovies         VARCHAR(25)     NOT NULL,

    -- Observed billing & contract attributes
    Contract                VARCHAR(20)     NOT NULL,
    PaperlessBilling        VARCHAR(5)      NOT NULL,
    PaymentMethod           VARCHAR(35)     NOT NULL,
    MonthlyCharges          DECIMAL(10, 2)  NOT NULL,
    TotalCharges            DECIMAL(12, 2)  NOT NULL,

    -- Observed historical target
    Churn                   VARCHAR(5)      NOT NULL,

    -- Derived analytical fields (separated from raw attributes for transparency)
    total_charges_imputed   TINYINT         NOT NULL DEFAULT 0,
    churn_flag              TINYINT         NOT NULL,
    tenure_band             VARCHAR(30)     NOT NULL,
    charge_band             VARCHAR(30)     NOT NULL,
    num_add_on_services     INT             NOT NULL,
    is_auto_pay             TINYINT         NOT NULL,

    PRIMARY KEY (customerID),
    INDEX idx_churn_flag (churn_flag),
    INDEX idx_contract (Contract),
    INDEX idx_tenure_band (tenure_band),
    INDEX idx_charge_band (charge_band)
);

-- Reusable view: segment-level churn and monthly revenue exposure
CREATE OR REPLACE VIEW vw_segment_churn_summary AS
SELECT
    Contract,
    InternetService,
    tenure_band,
    COUNT(*)                                                AS customer_count,
    SUM(churn_flag)                                         AS churned_customers,
    ROUND(AVG(churn_flag) * 100, 2)                         AS churn_rate_pct,
    ROUND(SUM(MonthlyCharges), 2)                           AS total_monthly_revenue,
    ROUND(SUM(CASE WHEN churn_flag = 1 THEN MonthlyCharges ELSE 0 END), 2)
                                                            AS churned_monthly_revenue
FROM customers
GROUP BY Contract, InternetService, tenure_band;
