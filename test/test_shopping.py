from pathlib import Path
from streamlit.testing.v1 import AppTest
from src.shopping import plan
from types import SimpleNamespace


def test_support_before_discount():
    row = SimpleNamespace(preferred_product="jean", top_season_product="jean",
        avg_days_between_orders=30, recency_days=32, return_count=2,
        return_rate=.2, discount_order_ratio=.6)
    assert plan(row)[0] == "Beden desteği"
    row.return_count = 1
    assert plan(row)[0] == "Kişisel indirim"
    assert plan(row)[-1] == "Şimdi"
    row.discount_order_ratio = .59
    assert plan(row)[0] == "Mevsimlik kombin"


def test_preview():
    app = AppTest.from_file(str(Path("src/dashboard.py").resolve()), default_timeout=30).run()
    app.button(key="nav_shopping").click().run()
    assert not app.exception and app.text_area
    app.text_area[0].set_value("<b>Deneme</b>").run()
    assert any("&lt;b&gt;Deneme" in item.value for item in app.markdown)
    app.text_input(key="shop_id").set_value("C99999").run()
    assert app.warning and not app.text_area


def test_phone_actions():
    app = AppTest.from_file(str(Path("src/dashboard.py").resolve()), default_timeout=30).run()
    app.button(key="nav_shopping").click().run()
    for cid, expected in [("C00001", "Tamamlayıcı"), ("C00004", "Örnek %10"), ("C00006", "beden rehberi")]:
        app.text_input(key="shop_id").set_value(cid).run()
        app.button(key=f"shop_action_{cid}").click().run()
        assert not app.exception
        assert any(expected in m.value for m in app.markdown)
