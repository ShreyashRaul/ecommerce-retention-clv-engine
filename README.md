# E-Commerce Customer Retention & CLV Engine

[![Live Demo](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://ecommerce-retention-clv-engine-drqemecc7kynnhe7g97jsv.streamlit.app/)
![Python](https://img.shields.io/badge/Python-3.x-blue?logo=python&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-Star%20Schema-4479A1?logo=mysql&logoColor=white)
![LightGBM](https://img.shields.io/badge/LightGBM-CLV%20%26%20Retention-brightgreen)

An end-to-end SQL analytics and machine learning pipeline built with **MySQL**, **Python (LightGBM)**, and **Streamlit**. The project transforms 20,000 raw e-commerce customer records into a normalized **Star Schema**, delivers executive cohort and acquisition channel analytics, and serves real-time **Repeat Buyer** and **Customer Lifetime Value (CLV)** predictions.

> **Live App:** [Launch the Interactive Dashboard](https://ecommerce-retention-clv-engine-drqemecc7kynnhe7g97jsv.streamlit.app/) *(runs live LightGBM inference in the cloud using pre-exported SQL view snapshots)*

---

## Architecture & Pipeline Flow

```text
Raw CSV (20,000 customers)
   │
   ▼  src/ingest_db.py
MySQL Staging Table (stg_ecommerce)
   │
   ▼  src/run_sql.py (sql/01–04)
Star Schema (dim_customers, fact_orders_summary, fact_sessions_summary)
   ├──► Analytical Views (vw_cohort_summary, vw_channel_economics, vw_country_category_clv)
   │       └──► Exported Snapshots (data/snapshots/*.csv for cloud fallback)
   └──► Leak-Free ML Feature Mart (vw_ml_feature_mart)
           │
           ▼  src/train_models.py
   Compressed LightGBM Pipelines (models/*.joblib)
           │
           ▼  app/main.py
   Interactive Streamlit Dashboard & Live Scoring Engine