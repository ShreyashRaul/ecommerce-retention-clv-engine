CREATE DATABASE IF NOT EXISTS ecommerce_retention;
USE ecommerce_retention;

-- 1 Raw Staging table(loaded directly from CSV)
DROP TABLE IF EXISTS stg_ecommerce;
CREATE TABLE stg_ecommerce (

    customer_id INT,
    name VARCHAR(150),
    email VARCHAR(150),
    country VARCHAR(10),
    age INT,
    age_group VARCHAR(20),
    signup_date DATE,
    marketing_opt_in BOOLEAN,
    total_orders INT,
    total_spent_usd DECIMAL(12,2),
    avg_order_values DECIMAL(12,2),
    avg_discount_pct DECIMAL(6,2),
    first_order_date DATETIME NULL,
    last_order_date DATETIME NULL,
    preferred_payment VARCHAR(50) NULL,
    preferred_device_ord VARCHAR(50) NULL,
    preferred_source VARCHAR(50) NULL,
    top_category_bought VARCHAR(100) NULL,
    avg_rating_given DECIMAL(4, 2) NULL,
    total_sessions INT,
    preferred_device_sess VARCHAR(50) NULL,
    preferred_source_sess VARCHAR(50) NULL,
    first_session_date DATETIME NULL,
    last_session_date DATETIME NULL,
    has_abandoned_cart TINYINT,
    clv_tier VARCHAR(30),
    is_repeat_customer TINYINT
    );

-- 2 Production Star Schema (PII stripped, strict keys)
DROP TABLE IF EXISTS fact_orders_summary;
DROP TABLE IF EXISTS fact_sessions_summary;
DROP TABLE IF EXISTS dim_customers;

CREATE TABLE dim_customers (
    customer_id INT PRIMARY KEY,
    country VARCHAR(10) NOT NULL,
    age INT NOT NULL,
    age_group VARCHAR(20) NOT NULL,
    signup_date DATE NOT NULL,
    cohort_month DATE NOT NULL,
    marketing_opt_in TINYINT(1) NOT NULL,
    clv_tier VARCHAR(30) NOT NULL,
    is_repeat_customer TINYINT(1) NOT NULL
);

CREATE TABLE fact_orders_summary (
    customer_id INT PRIMARY KEY,
    total_orders INT NOT NULL,
    total_spend_usd DECIMAL(12, 2) NOT NULL,
    avg_order_value DECIMAL(12, 2) NOT NULL,
    avg_discount_pct DECIMAL(6, 2) NOT NULL,
    first_order_date DATETIME NULL,
    last_order_date DATETIME NULL,
    preferred_payment VARCHAR(50) NULL,
    preferred_device_ord VARCHAR(50) NULL,
    preferred_source VARCHAR(50) NULL,
    top_category_bought VARCHAR(100) NULL,
    avg_rating_given DECIMAL(4, 2) NULL,
    FOREIGN KEY (customer_id) REFERENCES dim_customers(customer_id)
);

CREATE TABLE fact_sessions_summary (
    customer_id INT PRIMARY KEY,
    total_sessions INT NOT NULL,
    preferred_device_sess VARCHAR(50) NULL,
    preferred_source_sess VARCHAR(50) NULL,
    first_session_date DATETIME NULL,
    last_session_date DATETIME NULL,
    has_abandoned_cart TINYINT(1) NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES dim_customers(customer_id)
);