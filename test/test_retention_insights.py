import numpy as np
import pandas as pd
from src.retention_insights import contributions, totals, simulate
from src.api import load_prediction_data
from streamlit.testing.v1 import AppTest


def test_shap_exact():
    model, df = load_prediction_data()
    for cid in ("C00001", "C08201"):
        base, parts, prob = contributions(model, df, cid)
        assert np.isclose(1/(1+np.exp(-base-sum(parts.values()))), prob)
        assert set(parts) == set(model["raw_feature_cols"])


def test_counts_and_cost():
    df = pd.DataFrame(dict(campaigns_received=[4,0],campaign_opens=[3,0],
                           campaign_clicks=[2,0],campaign_conversions=[2,0]))
    assert totals(df) == ([4,3,2,2],1,1)
    assert simulate(100,0,1000,30,5) == (0,0,500,-500)
    assert simulate(100,3,1000,30,5) == (3,3000,500,400)


def test_campaign_screen():
    app = AppTest.from_file("../src/dashboard.py",default_timeout=20).run()
    app.button(key="nav_campaigns").click().run()
    assert not app.exception and len(app.metric) >= 7
    app.selectbox[0].select("Tişört").run()
    app.number_input[0].set_value(0.).run()
    assert not app.exception and app.metric[-1].value.startswith("-")


def test_explanation_screen(monkeypatch):
    import requests
    from unittest.mock import Mock
    from src.api import predict
    response = Mock(status_code=200)
    response.json.return_value = predict("C00001")
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: response)
    app = AppTest.from_file("../src/dashboard.py",default_timeout=20).run()
    app.button(key="nav_prediction").click().run()
    next(b for b in app.button if b.label == "Tahmin al").click().run()
    assert not app.exception
    assert any("neler etkili" in x.value for x in app.subheader)
