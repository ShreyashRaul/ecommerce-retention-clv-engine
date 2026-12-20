USE ecommerce_retention;

CREATE OR REPLACE VIEW vw_ml_feature_mart AS
WITH snapshot AS (
    SELECT DATE(MAX(last_session_date)) AS as_of_date
    FROM fact_sessions_summary
)
SELECT
    c.customer_id,
    -- Demographics & Acquisition
    c.country,
    c.age,
    c.age_group,
    c.marketing_opt_in,
    DATEDIFF(sn.as_of_date, c.signup_date) AS tenure_days,
    MONTH(c.signup_date) AS signup_month,

    -- Session & Funnel Behavior
    s.total_sessions,
    COALESCE(s.preferred_device_sess, 'no_session') AS preferred_device_sess,
    COALESCE(s.preferred_source_sess, 'no_session') AS preferred_source_sess,
    s.has_abandoned_cart,
    CASE
        WHEN s.first_session_date IS NOT NULL AND s.last_session_date IS NOT NULL
        THEN DATEDIFF(s.last_session_date, s.first_session_date)
        ELSE 0
    END AS session_active_span_days,
    CASE
        WHEN s.last_session_date IS NOT NULL
        THEN DATEDIFF(sn.as_of_date, DATE(s.last_session_date))
        ELSE NULL
    END AS days_since_last_session,

    -- Order & Engagement Signals
    COALESCE(o.preferred_payment, 'none') AS preferred_payment,
    COALESCE(o.preferred_device_ord, 'none') AS preferred_device_ord,
    COALESCE(o.preferred_source, 'none') AS preferred_source,
    COALESCE(o.top_category_bought, 'none') AS top_category_bought,
    o.avg_discount_pct,
    CASE WHEN o.avg_rating_given IS NOT NULL THEN 1 ELSE 0 END AS has_left_review,
    o.avg_rating_given,

    -- Ratios (safe against division by zero)
    ROUND(s.total_sessions / NULLIF(DATEDIFF(sn.as_of_date, c.signup_date), 0) * 30, 4) AS sessions_per_month,

    -- Targets (kept strictly separated during ML training)
    c.is_repeat_customer,
    o.total_orders,
    o.total_spend_usd,
    c.clv_tier
FROM dim_customers c
CROSS JOIN snapshot sn
JOIN fact_orders_summary o ON c.customer_id = o.customer_id
JOIN fact_sessions_summary s ON c.customer_id = s.customer_id;

-- Verify row count & preview
SELECT COUNT(*) AS total_rows FROM vw_ml_feature_mart;
SELECT * FROM vw_ml_feature_mart LIMIT 5;