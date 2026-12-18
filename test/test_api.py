import joblib
import pandas as pd
from src.config import RAW_CSV, BEST_MODEL_PATH
from fastapi.testclient import TestClient

from src.api import app


def test_predict_known_customer():
    with TestClient(app) as client:
        response = client.get("/predict/C00001")

    assert response.status_code == 200
    result = response.json()
    assert result["customer_id"] == "C00001"
    data = pd.read_csv(RAW_CSV)
    row = data.loc[data.customer_id == "C00001"]
    model = joblib.load(BEST_MODEL_PATH)
    score = float(model["pipeline"].predict_proba(row[model["raw_feature_cols"]])[0, 1])
    positive = score >= model["threshold"]
    label = ("Kritik" if score >= .75 else "Yüksek") if positive else (
        "Düşük" if score < .30 else "İzlenmeli"
    )
    assert result["churn_probability"] == round(score, 4)
    assert result["churn_prediction"] == int(positive)
    assert result["risk_level"] == label
    assert result["recommendation"]["action"]
    assert result["recommendation"]["reason"]
    assert result["signals"] == {
        key: int(row.iloc[0][key])
        for key in ("orders_prev_3m", "orders_last_3m", "recency_days", "support_tickets")
    }


def test_predict_unknown_customer():
    with TestClient(app) as client:
        response = client.get("/predict/NO-SUCH-CUSTOMER")

    assert response.status_code == 404
    assert response.json()["detail"] == "Müşteri bulunamadı."