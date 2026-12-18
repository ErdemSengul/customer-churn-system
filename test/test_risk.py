import pytest

from src.predict import risk
from src.api import load_prediction_data, predict
from src.train import predict_churn


@pytest.mark.parametrize("p,t,label", [
    (0, .54, "Düşük"),
    (.30, .54, "İzlenmeli"),
    (.54, .54, "Yüksek"),
    (.75, .54, "Kritik"),
    (.24, .24, "Yüksek"),
    (.76, .82, "İzlenmeli"),
    (1, .82, "Kritik")
])
def test_boundary(p, t, label):
    assert risk(p, t)[0] == label


def test_consistency():
    model, data = load_prediction_data()

    for row in predict_churn(data.head(5)).itertuples():

        item = predict(row.customer_id)

        assert (
            item["churn_prediction"]
            == row.churn_prediction
        )

        assert (
            item["churn_probability"]
            == row.churn_probability
        )

        assert (item["risk_level"], row.risk_tier) in [
            ("Düşük", "Dusuk_Risk"),
            ("İzlenmeli", "Izlenmeli"),
            ("Yüksek", "Yuksek_Risk"),
            ("Kritik", "Kritik_Risk")
        ]


def test_batch_matches_panel_at_boundaries():
    import numpy as np
    from src.predict import assign_risk_tiers
    values = np.array([0, .299, .30, .5427, .75, .76, 1])
    for threshold in (.24, .5427, .82):
        assert assign_risk_tiers(values, threshold).tolist() == [
            risk(p, threshold)[1] for p in values
        ]
