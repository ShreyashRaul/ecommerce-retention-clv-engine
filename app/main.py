import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import joblib
import pandas as pd
import plotly.express as px
import streamlit as st

from src.config import BASE_DIR, get_engine

st.set_page_config(
    page_title="E-Commerce Retention & CLV Engine",
    page_icon="📈",
    layout="wide",
)

MODELS_DIR = BASE_DIR / "models"


@st.cache_resource
def load_models():
    repeat_bundle = joblib.load(MODELS_DIR / "repeat_buyer_lgbm.joblib")
    clv_bundle = joblib.load(MODELS_DIR / "clv_tweedie_lgbm.joblib")
    return repeat_bundle, clv_bundle


@st.cache_data(ttl=600)
def load_sql_views():
    snap_dir = BASE_DIR / "data" / "snapshots"
    try:
        engine = get_engine(include_db=True)
        cohort = pd.read_sql("SELECT * FROM vw_cohort_summary ORDER BY cohort_month", engine)
        channel = pd.read_sql("SELECT * FROM vw_channel_economics", engine)
        country_cat = pd.read_sql(
            "SELECT * FROM vw_country_category_clv WHERE revenue_rank_in_country <= 3", engine
        )
        return cohort, channel, country_cat
    except Exception:
        cohort = pd.read_csv(snap_dir / "vw_cohort_summary.csv")
        channel = pd.read_csv(snap_dir / "vw_channel_economics.csv")
        country_cat = pd.read_csv(snap_dir / "vw_country_category_clv.csv")
        country_cat = country_cat[country_cat["revenue_rank_in_country"] <= 3]
        return cohort, channel, country_cat


st.title("E-Commerce Customer Retention & CLV Engine")
st.caption("MySQL Star Schema • Leak-Free LightGBM Models • Interactive Analytics")

tab_analytics, tab_predict = st.tabs(["📊 SQL Analytics & Cohorts", "🤖 Live CLV & Repeat Predictor"])

# ------------------------------------------------------------------
# TAB 1: SQL Analytics
# ------------------------------------------------------------------
with tab_analytics:
    try:
        cohort_df, channel_df, country_cat_df = load_sql_views()

        total_customers = int(channel_df["total_customers"].sum())
        total_revenue = float(channel_df["total_revenue_usd"].sum())
        avg_clv = total_revenue / total_customers if total_customers else 0.0
        weighted_repeat = (
            (channel_df["repeat_buyer_pct"] * channel_df["total_customers"]).sum()
            / total_customers
            if total_customers
            else 0.0
        )

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Customers", f"{total_customers:,}")
        c2.metric("Total Revenue", f"${total_revenue:,.0f}")
        c3.metric("Avg CLV", f"${avg_clv:,.2f}")
        c4.metric("Repeat Buyer Rate", f"{weighted_repeat:.1f}%")

        st.divider()

        col_l, col_r = st.columns(2)
        with col_l:
            st.subheader("Acquisition Channel Economics")
            fig_ch = px.bar(
                channel_df,
                x="traffic_source",
                y="total_revenue_usd",
                color="repeat_buyer_pct",
                color_continuous_scale="Tealgrn",
                labels={
                    "traffic_source": "Traffic Source",
                    "total_revenue_usd": "Total Revenue (USD)",
                    "repeat_buyer_pct": "Repeat %",
                },
            )
            st.plotly_chart(fig_ch, use_container_width=True)

        with col_r:
            st.subheader("Monthly Cohort Revenue & Repeat Rate")
            fig_co = px.line(
                cohort_df,
                x="cohort_month",
                y="repeat_rate_among_buyers_pct",
                markers=True,
                labels={
                    "cohort_month": "Signup Cohort Month",
                    "repeat_rate_among_buyers_pct": "Repeat Rate Among Buyers (%)",
                },
            )
            st.plotly_chart(fig_co, use_container_width=True)

        st.subheader("Top 3 Categories by Country")
        st.dataframe(country_cat_df, use_container_width=True, hide_index=True)

    except Exception as e:
        st.error(f"Could not load SQL views or snapshots: {e}")

# ------------------------------------------------------------------
# TAB 2: Live ML Prediction
# ------------------------------------------------------------------
with tab_predict:
    st.subheader("Score a Customer Profile")
    st.write("Predict repeat-buyer likelihood (ROC-AUC 0.8186) and expected CLV (Tweedie LightGBM).")

    repeat_bundle, clv_bundle = load_models()

    with st.form("predict_form"):
        p1, p2, p3 = st.columns(3)

        with p1:
            country = st.selectbox("Country", ["US", "IN", "GB", "DE", "FR", "BR", "JP", "AU", "AE", "CA"])
            age = st.number_input("Age", min_value=18, max_value=90, value=30)
            age_group = st.selectbox("Age Group", ["18-24", "25-34", "35-44", "45-54", "55+"])
            marketing_opt_in = st.selectbox("Marketing Opt-In", [1, 0], format_func=lambda x: "Yes" if x == 1 else "No")
            signup_month = st.slider("Signup Month", 1, 12, 6)

        with p2:
            tenure_days = st.number_input("Tenure (days)", min_value=1, max_value=3000, value=450)
            total_sessions = st.number_input("Total Sessions", min_value=0, max_value=200, value=8)
            session_active_span_days = st.number_input("Session Active Span (days)", min_value=0, max_value=3000, value=240)
            days_since_last_session = st.number_input("Days Since Last Session", min_value=0, max_value=2000, value=30)
            has_abandoned_cart = st.selectbox("Has Abandoned Cart", [0, 1], format_func=lambda x: "Yes" if x == 1 else "No")

        with p3:
            preferred_device_sess = st.selectbox("Preferred Device", ["mobile", "desktop", "tablet", "no_session"])
            preferred_source_sess = st.selectbox("Traffic Source", ["organic", "direct", "email", "paid", "social", "no_session"])
            preferred_payment = st.selectbox("Preferred Payment", ["card", "paypal", "wallet", "cod", "none"])
            top_category_bought = st.selectbox(
                "Top Category Bought",
                ["Beauty", "Books", "Electronics", "Fashion", "Home", "Sports", "none"],
            )
            avg_discount_pct = st.slider("Avg Discount (%)", 0.0, 50.0, 7.5, step=0.5)
            has_left_review = st.selectbox("Left a Review?", [0, 1], format_func=lambda x: "Yes" if x == 1 else "No")
            avg_rating_given = st.slider("Avg Rating (if reviewed)", 1.0, 5.0, 4.0, step=0.1)

        submitted = st.form_submit_button("Predict Retention & CLV", type="primary")

    if submitted:
        sessions_per_month = (total_sessions / tenure_days * 30.0) if tenure_days > 0 else 0.0
        row = pd.DataFrame([{
            "country": country,
            "age": age,
            "age_group": age_group,
            "marketing_opt_in": marketing_opt_in,
            "tenure_days": tenure_days,
            "signup_month": signup_month,
            "total_sessions": total_sessions,
            "preferred_device_sess": preferred_device_sess,
            "preferred_source_sess": preferred_source_sess,
            "has_abandoned_cart": has_abandoned_cart,
            "session_active_span_days": session_active_span_days,
            "days_since_last_session": days_since_last_session,
            "preferred_payment": preferred_payment,
            "top_category_bought": top_category_bought,
            "avg_discount_pct": avg_discount_pct,
            "has_left_review": has_left_review,
            "avg_rating_given": avg_rating_given if has_left_review == 1 else None,
            "sessions_per_month": sessions_per_month,
        }])

        rep_cols = repeat_bundle["cat_cols"] + repeat_bundle["num_cols"]
        clv_cols = clv_bundle["cat_cols"] + clv_bundle["num_cols"]

        repeat_prob = float(repeat_bundle["pipeline"].predict_proba(row[rep_cols])[0, 1])
        pred_clv = float(max(0.0, clv_bundle["pipeline"].predict(row[clv_cols])[0]))

        m1, m2 = st.columns(2)
        m1.metric("Repeat Buyer Probability", f"{repeat_prob * 100:.1f}%")
        m2.metric("Predicted CLV (USD)", f"${pred_clv:,.2f}")