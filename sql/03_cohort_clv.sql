USE ecommerce_retention;

-- View 1: Cohort Retention & Conversion by Signup Cohort Month
CREATE OR REPLACE VIEW vw_cohort_summary AS
SELECT
    c.cohort_month,
    COUNT(c.customer_id) AS cohort_size,
    SUM(CASE WHEN o.total_orders > 0 THEN 1 ELSE 0 END) AS buyers,
    ROUND(
        100.0 * SUM(CASE WHEN o.total_orders > 0 THEN 1 ELSE 0 END) / COUNT(c.customer_id),
        2
    ) AS buyer_conversion_pct,
    SUM(c.is_repeat_customer) AS repeat_buyers,
    ROUND(
        100.0 * SUM(c.is_repeat_customer) / NULLIF(SUM(CASE WHEN o.total_orders > 0 THEN 1 ELSE 0 END), 0),
        2
    ) AS repeat_rate_among_buyers_pct,
    ROUND(AVG(o.total_spend_usd), 2) AS avg_clv_usd,
    ROUND(SUM(o.total_spend_usd), 2) AS total_cohort_revenue_usd
FROM dim_customers c
JOIN fact_orders_summary o ON c.customer_id = o.customer_id
GROUP BY c.cohort_month
ORDER BY c.cohort_month;

-- View 2: Traffic Source / Acquisition Channel Economics
CREATE OR REPLACE VIEW vw_channel_economics AS
SELECT
    COALESCE(s.preferred_source_sess, 'no_session') AS traffic_source,
    COUNT(c.customer_id) AS total_customers,
    SUM(CASE WHEN o.total_orders > 0 THEN 1 ELSE 0 END) AS converting_customers,
    ROUND(100.0 * SUM(c.is_repeat_customer) / COUNT(c.customer_id), 2) AS repeat_buyer_pct,
    ROUND(100.0 * SUM(s.has_abandoned_cart) / COUNT(c.customer_id), 2) AS cart_abandonment_pct,
    ROUND(AVG(o.avg_order_value), 2) AS avg_order_value_usd,
    ROUND(AVG(o.total_spend_usd), 2) AS avg_clv_usd,
    ROUND(SUM(o.total_spend_usd), 2) AS total_revenue_usd
FROM dim_customers c
JOIN fact_orders_summary o ON c.customer_id = o.customer_id
JOIN fact_sessions_summary s ON c.customer_id = s.customer_id
GROUP BY COALESCE(s.preferred_source_sess, 'no_session')
ORDER BY total_revenue_usd DESC;

-- View 3: Country & Category CLV Ranking (using Window Function)
CREATE OR REPLACE VIEW vw_country_category_clv AS
WITH grouped AS (
    SELECT
        c.country,
        COALESCE(o.top_category_bought, 'No Purchase') AS category,
        COUNT(c.customer_id) AS customers,
        ROUND(AVG(o.total_spend_usd), 2) AS avg_clv_usd,
        ROUND(SUM(o.total_spend_usd), 2) AS total_revenue_usd
    FROM dim_customers c
    JOIN fact_orders_summary o ON c.customer_id = o.customer_id
    GROUP BY c.country, COALESCE(o.top_category_bought, 'No Purchase')
)
SELECT
    *,
    DENSE_RANK() OVER (PARTITION BY country ORDER BY total_revenue_usd DESC) AS revenue_rank_in_country
FROM grouped;

-- Quick preview of your views
SELECT * FROM vw_cohort_summary LIMIT 10;
SELECT * FROM vw_channel_economics;
SELECT * FROM vw_country_category_clv WHERE revenue_rank_in_country <= 3 LIMIT 15;