from fastapi.testclient import TestClient

from src.api import app


def test_predict_known_customer():
    with TestClient(app) as client:
        response = client.get("/predict/C00001")

    assert response.status_code == 200
    result = response.json()
    assert result["customer_id"] == "C00001"
    assert result["churn_probability"] == 0.2282
    assert result["churn_prediction"] == 0
    assert result["risk_level"] == "Düşük"
    assert result["recommendation"]["action"]
    assert result["recommendation"]["reason"]
    assert result["signals"] == {
        "orders_prev_3m": 3,
        "orders_last_3m": 4,
        "recency_days": 49,
        "support_tickets": 1,
    }


def test_predict_unknown_customer():
    with TestClient(app) as client:
        response = client.get("/predict/NO-SUCH-CUSTOMER")

    assert response.status_code == 404
    assert response.json()["detail"] == "Müşteri bulunamadı."