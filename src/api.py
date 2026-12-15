from functools import lru_cache

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException

from src.config import BEST_MODEL_PATH
from src.retention import recommend_action

app = FastAPI(title="Customer Churn API")

SIGNAL_COLUMNS = (
    "orders_prev_3m",
    "orders_last_3m",
    "recency_days",
    "support_tickets",
)


from time import monotonic
from src.data_loader import load_customers, DatabaseError


@lru_cache(maxsize=1)
def _postgres_data(minute, model_version):
    model = joblib.load(BEST_MODEL_PATH)
    try:
        customers = load_customers()
    except DatabaseError as exc:
        raise HTTPException(503, "PostgreSQL bağlantısı kurulamadı.") from exc
    if customers.empty:
        raise HTTPException(503, "Müşteri tablosu boş.")
    return model, customers


def load_prediction_data():
    return _postgres_data(int(monotonic() // 60), BEST_MODEL_PATH.stat().st_mtime_ns)


@app.get("/health")
def health():
    _, customers = load_prediction_data()
    return {"status": "ok", "source": "PostgreSQL", "customers": len(customers)}


@app.get("/predict/{customer_id}")
def predict(customer_id: str):
    model, customers = load_prediction_data()
    customer = customers.loc[customers["customer_id"] == customer_id]

    if customer.empty:
        raise HTTPException(status_code=404, detail="Müşteri bulunamadı.")

    features = customer[model["raw_feature_cols"]]
    probability = float(model["pipeline"].predict_proba(features)[0, 1])
    threshold = float(model["threshold"])
    will_churn = probability >= threshold

    from src.predict import risk
    risk_level = risk(probability, threshold)[0]

    profile = customer.iloc[0]
    signals = {
        field: int(profile[field]) if pd.notna(profile[field]) else None
        for field in SIGNAL_COLUMNS
    }

    return {
        "customer_id": customer_id,
        "churn_probability": round(probability, 4),
        "churn_prediction": int(will_churn),
        "risk_level": risk_level,
        "recommendation": recommend_action(profile, risk_level),
        "signals": signals,
    }


@app.get("/customers")
def list_customers():
    _, customers = load_prediction_data()
    columns = [
        "customer_id",
        "region",
        "city",
        "loyalty_segment",
        "tenure_months",
        "recency_days",
        "orders_prev_3m",
        "orders_last_3m",
        "spend_last_12m",
        "complaint_count",
        "support_tickets",
        "churn",
    ]
    records = customers[columns].astype(object)
    records = records.where(records.notna(), None)

    return {"total": len(records), "customers": records.to_dict("records")}


def calculate_risk_groups():
    model, customers = load_prediction_data()
    features = customers[model["raw_feature_cols"]]
    probabilities = model["pipeline"].predict_proba(features)[:, 1]

    groups = [
        {"lower_percent": lower, "upper_percent": lower + 10, "customers": []}
        for lower in range(0, 100, 10)
    ]

    for customer_id, score in zip(customers["customer_id"], probabilities, strict=True):
        probability = float(score)
        group_index = min(int(probability * 10), 9)
        groups[group_index]["customers"].append({
            "customer_id": customer_id,
            "churn_probability": probability,
        })

    for group in groups:
        group["count"] = len(group["customers"])

    return {"total": len(customers), "groups": groups}


@app.get("/risk-groups")
def risk_groups():
    return calculate_risk_groups()