from pathlib import Path
from streamlit.testing.v1 import AppTest
from src.api import load_prediction_data


def test_payment_impact_values():
    model, data = load_prediction_data()
    group = data[data.payment_method == "kredi_karti"]
    assert not group.empty
    features = group[model["raw_feature_cols"]]
    scores = model["pipeline"].predict_proba(features)[:, 1]
    loss = [0.20 * (min(1.0, float(p) + 0.05) - p) for p in scores]
    revenue = sum(
        delta * spend
        for delta, spend in zip(loss, group.spend_last_12m.fillna(0))
    )
    panel = str(Path("src/dashboard.py").resolve())
    app = AppTest.from_file(panel, default_timeout=20).run()
    app.button(key="nav_bug_impact").click().run()
    assert not app.exception and not app.error
    assert [m.value for m in app.metric[:3]] == [
        f"{len(group) * 0.20:.0f}",
        f"{sum(loss):.2f}",
        f"{revenue:.2f} TL",
    ]
