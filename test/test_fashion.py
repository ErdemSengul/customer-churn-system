from pathlib import Path
from streamlit.testing.v1 import AppTest
from src.fashion import load_view, summarize
from src.config import BEST_MODEL_PATH
from time import monotonic
import pytest


def test_fashion_totals():
    df, threshold = load_view(int(monotonic() // 60), BEST_MODEL_PATH.stat().st_mtime_ns)
    groups = summarize(df)
    assert groups.people.sum() == df.customer_id.nunique()
    assert groups.flagged.sum() == (df.score >= threshold).sum()
    assert groups.spend.sum() == pytest.approx(df.spend_last_12m.sum())
    assert "Diğer" not in set(groups.category)


def test_category_navigation():
    path = Path(__file__).resolve().parents[1] / "src/dashboard.py"
    app = AppTest.from_file(str(path), default_timeout=20).run()
    assert not app.exception and not app.error
    assert len(app.dataframe[0].value) == 15
    app.button(key="nav_categories").click().run()
    app.selectbox[0].select("Marmara").run()
    app.selectbox[1].select("Jean").run()
    assert not app.exception and not app.error
    count = len(app.dataframe[0].value)
    assert count == int(app.metric[1].value.replace(".", ""))
    app.checkbox[0].uncheck().run()
    assert len(app.dataframe[0].value) >= count
    app.button(key="nav_portfolio").click().run()
    assert app.button(key="load_portfolio")
