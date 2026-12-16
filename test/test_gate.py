from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest


@pytest.mark.parametrize("customers, money, loss_alert, money_alert", [
    (25, 200000, True, True),
    (25, 500000, True, False),
    (100, 200000, False, True),
    (100, 500000, False, False),
])
def test_release_advice(customers, money, loss_alert, money_alert):
    path = str(Path("src/dashboard.py").resolve())
    app = AppTest.from_file(path, default_timeout=20).run()
    app.button(key="nav_bug_impact").click().run()
    app.number_input[0].set_value(customers)
    app.number_input[1].set_value(money).run()
    assert not app.exception and not app.error
    text = " ".join(w.value for w in app.warning)
    assert ("Ek müşteri kaybı sınırı aşıldı" in text) == loss_alert
    assert ("Ciro riski sınırı aşıldı" in text) == money_alert
    assert bool(app.success) == (not loss_alert and not money_alert)
