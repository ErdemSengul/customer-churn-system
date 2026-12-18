import os
from pathlib import Path
from unittest.mock import Mock

import requests
from streamlit.testing.v1 import AppTest

DASHBOARD = Path(__file__).resolve().parents[1] / "src" / "dashboard.py"


def submit_prediction():
    dashboard = AppTest.from_file(str(DASHBOARD)).run()
    dashboard.button(key="nav_prediction").click().run()

    submit = next(
        button for button in dashboard.button
        if button.label == "Tahmin al"
    )
    submit.click().run()
    return dashboard


def test_dashboard_displays_prediction(monkeypatch):
    response = Mock(status_code=200)
    response.json.return_value = {
        "churn_probability": 0.2282,
        "risk_level": "Düşük",
    }
    get = Mock(return_value=response)
    monkeypatch.setattr(requests, "get", get)

    dashboard = submit_prediction()

    assert not dashboard.exception
    assert dashboard.metric[0].value == "%22,82"
    assert any("Düşük" in item.value for item in dashboard.markdown)
    get.assert_called_once_with(
        os.getenv("CHURN_API_URL", "http://127.0.0.1:8000") + "/predict/C00001",
        timeout=10,
    )


def test_dashboard_reports_unreachable_api(monkeypatch):
    get = Mock(side_effect=requests.ConnectionError)
    monkeypatch.setattr(requests, "get", get)

    dashboard = submit_prediction()

    assert not dashboard.exception
    assert any(
        "Tahmin API’sine ulaşılamıyor" in error.value
        for error in dashboard.error
    )