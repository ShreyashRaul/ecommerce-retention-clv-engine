from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier, LGBMRegressor
from sklearn.compose import ColumnTransformer
from sklearn.metrics import (
    average_precision_score,
    mean_absolute_error,
    r2_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from src.config import BASE_DIR, get_engine

MODELS_DIR = BASE_DIR / "models"
MODELS_DIR.mkdir(exist_ok=True)


def load_feature_mart() -> pd.DataFrame:
    engine = get_engine(include_db=True)
    df = pd.read_sql("SELECT * FROM vw_ml_feature_mart", con=engine)
    print(f"Loaded {len(df):,} rows from MySQL view vw_ml_feature_mart.")
    return df


def build_preprocessor(cat_cols: list[str], num_cols: list[str]) -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_cols),
            ("num", "passthrough", num_cols),
        ]
    )


def train_repeat_classifier(df: pd.DataFrame) -> None:
    print("\n--- Training Model 1: Repeat Buyer Classifier (LightGBM) ---")
    cat_cols = [
        "country",
        "age_group",
        "preferred_device_sess",
        "preferred_source_sess",
    ]
    num_cols = [
        "age",
        "marketing_opt_in",
        "tenure_days",
        "signup_month",
        "total_sessions",
        "has_abandoned_cart",
        "session_active_span_days",
        "days_since_last_session",
        "sessions_per_month",
    ]

    X = df[cat_cols + num_cols]
    y = df["is_repeat_customer"].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    pipe = Pipeline([
        ("prep", build_preprocessor(cat_cols, num_cols)),
        ("model", LGBMClassifier(
            n_estimators=250,
            learning_rate=0.05,
            num_leaves=31,
            class_weight="balanced",
            random_state=42,
            verbose=-1,
        )),
    ])

    pipe.fit(X_train, y_train)
    probs = pipe.predict_proba(X_test)[:, 1]
    roc = roc_auc_score(y_test, probs)
    pr_auc = average_precision_score(y_test, probs)
    print(f"Repeat Buyer Test ROC-AUC: {roc:.4f} | PR-AUC: {pr_auc:.4f}")

    out_path = MODELS_DIR / "repeat_buyer_lgbm.joblib"
    joblib.dump({"pipeline": pipe, "cat_cols": cat_cols, "num_cols": num_cols}, out_path, compress=3)
    print(f"Saved model -> {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")


def train_clv_regressor(df: pd.DataFrame) -> None:
    print("\n--- Training Model 2: CLV Regressor (LightGBM Tweedie) ---")
    cat_cols = [
        "country",
        "age_group",
        "preferred_device_sess",
        "preferred_source_sess",
        "preferred_payment",
        "top_category_bought",
    ]
    num_cols = [
        "age",
        "marketing_opt_in",
        "tenure_days",
        "signup_month",
        "total_sessions",
        "has_abandoned_cart",
        "session_active_span_days",
        "days_since_last_session",
        "avg_discount_pct",
        "has_left_review",
        "avg_rating_given",
        "sessions_per_month",
    ]

    X = df[cat_cols + num_cols]
    y = df["total_spend_usd"].astype(float)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    pipe = Pipeline([
        ("prep", build_preprocessor(cat_cols, num_cols)),
        ("model", LGBMRegressor(
            objective="tweedie",
            tweedie_variance_power=1.5,
            n_estimators=300,
            learning_rate=0.05,
            num_leaves=31,
            random_state=42,
            verbose=-1,
        )),
    ])

    pipe.fit(X_train, y_train)
    preds = np.clip(pipe.predict(X_test), 0, None)
    mae = mean_absolute_error(y_test, preds)
    r2 = r2_score(y_test, preds)
    print(f"CLV Test MAE: ${mae:,.2f} | R2: {r2:.4f}")

    out_path = MODELS_DIR / "clv_tweedie_lgbm.joblib"
    joblib.dump({"pipeline": pipe, "cat_cols": cat_cols, "num_cols": num_cols}, out_path, compress=3)
    print(f"Saved model -> {out_path} ({out_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    df_mart = load_feature_mart()
    train_repeat_classifier(df_mart)
    train_clv_regressor(df_mart)