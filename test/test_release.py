from pathlib import Path
from streamlit.testing.v1 import AppTest
import pytest

@pytest.mark.parametrize("share,impact", [(20,5),(20,0),(0,5),(100,40)])
def test_bug_impact(share, impact):
    app = AppTest.from_file(str(Path("src/dashboard.py").resolve()), default_timeout=20).run()
    app.button(key="nav_bug_impact").click().run()
    app.slider[0].set_value(share)
    app.slider[1].set_value(impact).run()
    assert not app.exception and not app.error
    exposed, lost, money, before, after = [
        float(m.value.replace("%","").split()[0]) for m in app.metric
    ]
    assert 0 <= before <= after <= 100
    assert 0 <= lost <= exposed + 0.5
    assert money >= 0
    if share == 0 or impact == 0:
        assert lost == money == 0
        assert before == after
    else:
        assert lost > 0 and money > 0 and after > before
    if share == 0:
        assert exposed == 0
