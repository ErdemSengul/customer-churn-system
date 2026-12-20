import os
from urllib.parse import quote

import altair as alt
import requests
import streamlit as st
from src.appearance import apply_mode, dark

from src.portfolio import render_portfolio
from src.risk_groups import render_risk_groups

API_URL = os.getenv("CHURN_API_URL", "http://127.0.0.1:8000")

RISK_COLORS = {
    "Düşük": ("green", "#12805C"),
    "İzlenmeli": ("blue", "#3264AB"),
    "Yüksek": ("orange", "#B56D13"),
    "Kritik": ("red", "#BC3F50"),
}

MENU_ITEMS = [
    ("nav_overview", "Genel bakış", ":material/dashboard:"),
    ("nav_categories", "Kategori analizi", ":material/checkroom:"),
    ("nav_portfolio", "Müşteri portföyü", ":material/groups:"),
    ("nav_risk", "Risk grupları", ":material/bar_chart:"),
    ("nav_prediction", "Müşteri tahmini", ":material/person_search:"),
    ("nav_shopping", "Alışveriş asistanı", ":material/shopping_bag:"),
    ("nav_twin", "Müşteri senaryosu", ":material/science:"),
    ("nav_tasks", "Görevler", ":material/task_alt:"),
    ("nav_campaigns", "Kampanya takibi", ":material/campaign:"),
    ("nav_budget", "Bütçe simülasyonu", ":material/payments:"),
    ("nav_bug_impact", "Hata etkisi", ":material/bug_report:"),
]


def render_probability_chart(probability, color):
    scale = alt.Scale(domain=[0, 100], nice=False)
    axis = alt.Axis(
        values=[0, 25, 50, 75, 100],
        labelExpr="datum.value + '%'",
        grid=False,
        domain=False,
        ticks=False,
        labelPadding=8,
        labelColor="#ece6f6" if dark() else "#433955",
    )
    x_axis = alt.X("value:Q", scale=scale, axis=axis, title=None)

    track = (
        alt.Chart(alt.Data(values=[{"value": 100}]))
        .mark_bar(size=14, color="#393747" if dark() else "#E2E8F0", cornerRadius=7)
        .encode(x=x_axis)
    )
    fill = (
        alt.Chart(alt.Data(values=[{"value": probability * 100}]))
        .mark_bar(size=14, color=color, cornerRadius=7)
        .encode(
            x=x_axis,
            tooltip=alt.Tooltip(
                "value:Q", title="Ayrılma olasılığı (%)", format=".2f"
            ),
        )
    )
    chart = (track + fill).properties(background="transparent", height=35).configure_view(strokeWidth=0)
    st.altair_chart(chart, width="stretch")


def display_count(value):
    return "—" if value is None else str(value)


def render_signals(signals):
    previous = display_count(signals["orders_prev_3m"])
    recent = display_count(signals["orders_last_3m"])

    with st.container(border=True):
        st.subheader(":material/analytics: Müşteri sinyalleri")

        orders_column, recency_column, support_column = st.columns([1.3, 1, 1])

        with orders_column:
            st.metric("Sipariş değişimi", f"{previous} → {recent}")
            st.caption("Önceki 3 ay → Son 3 ay")

        recency_column.metric(
            "Son alışverişten beri",
            display_count(signals["recency_days"]),
            help="Son alışverişten bu yana geçen gün sayısı.",
        )
        recency_column.caption("Gün")

        support_column.metric(
            "Destek talepleri",
            display_count(signals["support_tickets"]),
        )


def render_prediction():
    form_column, result_column = st.columns([1, 2], gap="large")

    with form_column:
        with st.form("prediction", border=True):
            st.subheader(":material/person_search: Müşteri sorgula")
            customer_id = st.text_input(
                "Müşteri numarası", value="C00001"
            ).strip().upper()
            submitted = st.form_submit_button(
                "Tahmin al",
                type="primary",
                icon=":material/query_stats:",
                width="stretch",
            )

    with result_column:
        with st.container(border=True):
            st.subheader(":material/monitoring: Tahmin sonucu")

            if submitted:
                st.session_state["last_prediction_id"] = customer_id
            elif st.session_state.get("last_prediction_id") == customer_id and customer_id:
                submitted = True

            if not submitted:
                st.info(
                    "Bir müşteri numarası girip Tahmin al’a bas.",
                    icon=":material/info:",
                )
                return

            if not customer_id:
                st.warning("Müşteri numarasını gir.")
                return

            try:
                with st.spinner("Model tahmini hazırlanıyor…"):
                    response = requests.get(
                        f"{API_URL}/predict/{quote(customer_id, safe='')}",
                        timeout=10,
                    )

                if response.status_code == 404:
                    st.warning("Bu numarayla müşteri bulunamadı. Numarayı kontrol et.")
                    return

                response.raise_for_status()
                result = response.json()
            except requests.Timeout:
                st.error("API zamanında yanıt vermedi. Biraz sonra tekrar dene.")
                return
            except requests.ConnectionError:
                st.error("Tahmin API’sine ulaşılamıyor. API sunucusunu kontrol et.")
                return
            except requests.RequestException:
                st.error("Tahmin alınamadı. Biraz sonra tekrar dene.")
                return

            probability = result["churn_probability"]
            risk = result["risk_level"]
            badge_color, chart_color = RISK_COLORS.get(risk, ("gray", "#64748B"))

            st.caption(f"Müşteri {customer_id}")
            metric_column, risk_column = st.columns([2, 1])
            metric_column.metric(
                "Ayrılma olasılığı",
                f"%{probability * 100:.2f}".replace(".", ","),
            )
            risk_column.caption("Risk seviyesi")
            risk_column.markdown(f":{badge_color}-badge[{risk}]")
            render_probability_chart(probability, chart_color)

        from src.retention_insights import explain
        explain(customer_id, probability)

        signals = result.get("signals")
        if signals:
            render_signals(signals)

        recommendation = result.get("recommendation")
        if recommendation:
            with st.container(border=True):
                st.subheader(":material/lightbulb: Önerilen aksiyon")
                st.write(recommendation["action"])
                st.caption(recommendation["reason"])
                if recommendation.get("team"):
                    st.markdown("**Önerilen sorumlu ekip**")
                    st.write(recommendation["team"])
                    st.markdown("**İlk inceleme süresi**")
                    st.write(recommendation["review_within"])
                    st.markdown("**Takip adımı**")
                    st.write(recommendation["follow_up"])


def select_page(page_name):
    st.session_state["active_page"] = page_name


st.set_page_config(page_title="ChurnShield AI · Hazır Giyim", layout="wide")
from src.visual import theme, brand, banner
theme()
apply_mode()

if "active_page" not in st.session_state:
    st.session_state["active_page"] = "Genel bakış"

page = st.session_state["active_page"]

with st.sidebar:
    brand()
    from src.appearance import selector
    selector()

    sections = {"nav_overview": "GENEL", "nav_portfolio": "MÜŞTERİLER",
                "nav_tasks": "OPERASYON", "nav_bug_impact": "YAZILIM KALİTESİ"}
    for key, label, icon in MENU_ITEMS:
        if key in sections:
            st.markdown(f'<div style="padding:7px 0 19px 12px;font-size:10px;letter-spacing:.15em;font-weight:700;color:#bfb0d2">{sections[key]}</div>', unsafe_allow_html=True)
        st.button(
            label,
            key=key,
            icon=icon,
            type="primary" if page == label else "secondary",
            width="stretch",
            on_click=select_page,
            args=(label,),
        )

descriptions = {
    "Müşteri portföyü": "Bölge, sadakat segmenti ve alışveriş geçmişine göre müşterileri incele.",
    "Risk grupları": "Risk aralığı seçerek ilgili müşterilere ve önerilen aksiyonlara ulaş.",
    "Müşteri tahmini": "Bir müşterinin 90 günlük riskini ve önerilen takip adımını görüntüle.",
    "Müşteri senaryosu": "Destek ve şikâyet sayılarının model puanına etkisini karşılaştır.",
    "Görevler": "İnceleme görevlerini aç, yaklaşan süreleri takip et ve sonuçları kaydet.",
    "Bütçe simülasyonu": "Maliyet, marj ve risk varsayımlarıyla müdahale bütçesini planla.",
    "Hata etkisi": "Ödeme sorunlarının müşteri kaybı ve ciro üzerindeki olası etkisini karşılaştır.",
}
if page in descriptions:
    titles = {"Müşteri portföyü":"Portföy analizi", "Risk grupları":"Risk dağılımı",
              "Müşteri tahmini":"Bireysel risk analizi", "Müşteri senaryosu":"Davranış simülasyonu",
              "Görevler":"Müşteri takibi", "Bütçe simülasyonu":"Bütçe planlama", "Hata etkisi":"Yayın riski"}
    banner(titles[page], descriptions[page])
if page in ("Genel bakış", "Kategori analizi"):
    from src.fashion import render_fashion
    render_fashion(page == "Kategori analizi")
elif page == "Alışveriş asistanı":
    from src.shopping import render_shopping
    render_shopping()
elif page == "Müşteri portföyü":
    render_portfolio(API_URL)
elif page == "Hata etkisi":
    from src.bug_impact import render_bug_impact
    render_bug_impact()
elif page == "Müşteri senaryosu":
    from src.twin import render_twin
    render_twin()
elif page == "Bütçe simülasyonu":
    from src.budget import render_budget
    render_budget(API_URL)
elif page == "Kampanya takibi":
    from src.retention_insights import campaigns
    campaigns()
elif page == "Görevler":
    from src.task_board import render_tasks
    render_tasks(API_URL)
elif page == "Risk grupları":
    render_risk_groups(API_URL)
else:
    render_prediction()