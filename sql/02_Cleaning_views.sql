USE ecommerce_retention;

-- Disable FK checks temporarily so we can cleanly re-run this ETL script idempotently
SET FOREIGN_KEY_CHECKS = 0;

TRUNCATE TABLE fact_sessions_summary;
TRUNCATE TABLE fact_orders_summary;
TRUNCATE TABLE dim_customers;

-- 1. Load dim_customers (PII stripped: name & email excluded)
INSERT INTO dim_customers (
    customer_id,
    country,
    age,
    age_group,
    signup_date,
    cohort_month,
    marketing_opt_in,
    clv_tier,
    is_repeat_customer
)
SELECT
    customer_id,
    UPPER(TRIM(country)) AS country,
    age,
    TRIM(age_group) AS age_group,
    signup_date,
    DATE_FORMAT(signup_date, '%Y-%m-01') AS cohort_month,
    CASE WHEN marketing_opt_in = 1 THEN 1 ELSE 0 END AS marketing_opt_in,
    LOWER(TRIM(clv_tier)) AS clv_tier,
    CASE WHEN is_repeat_customer = 1 THEN 1 ELSE 0 END AS is_repeat_customer
FROM stg_ecommerce
WHERE customer_id IS NOT NULL;

-- 2. Load fact_orders_summary
INSERT INTO fact_orders_summary (
    customer_id,
    total_orders,
    total_spend_usd,
    avg_order_value,
    avg_discount_pct,
    first_order_date,
    last_order_date,
    preferred_payment,
    preferred_device_ord,
    preferred_source,
    top_category_bought,
    avg_rating_given
)
SELECT
    customer_id,
    COALESCE(total_orders, 0),
    COALESCE(total_spend_usd, 0.00),
    COALESCE(avg_order_value, 0.00),
    COALESCE(avg_discount_pct, 0.00),
    first_order_date,
    last_order_date,
    LOWER(TRIM(preferred_payment)),
    LOWER(TRIM(preferred_device_ord)),
    LOWER(TRIM(preferred_source)),
    TRIM(top_category_bought),
    avg_rating_given -- Kept NULL intentionally when no review was left
FROM stg_ecommerce
WHERE customer_id IS NOT NULL;

-- 3. Load fact_sessions_summary
INSERT INTO fact_sessions_summary (
    customer_id,
    total_sessions,
    preferred_device_sess,
    preferred_source_sess,
    first_session_date,
    last_session_date,
    has_abandoned_cart
)
SELECT
    customer_id,
    COALESCE(total_sessions, 0),
    LOWER(TRIM(preferred_device_sess)),
    LOWER(TRIM(preferred_source_sess)),
    first_session_date,
    last_session_date,
    CASE WHEN has_abandoned_cart = 1 THEN 1 ELSE 0 END
FROM stg_ecommerce
WHERE customer_id IS NOT NULL;

SET FOREIGN_KEY_CHECKS = 1;

-- Quick Row-Count Verification
SELECT 'dim_customers' AS table_name, COUNT(*) AS row_count FROM dim_customers
UNION ALL
SELECT 'fact_orders_summary', COUNT(*) FROM fact_orders_summary
UNION ALL
SELECT 'fact_sessions_summary', COUNT(*) FROM fact_sessions_summary;
