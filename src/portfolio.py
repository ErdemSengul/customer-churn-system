import altair as alt
import pandas as pd
import requests
import streamlit as st
from src.appearance import dark

from src.risk_groups import load_risk_groups

ACCENT = "#7041b6"
GRID = "#E2E8F0"
TEXT = "#334155"
CHART_HEIGHT = 220


@st.cache_data(ttl=60, show_spinner=False)
def load_customers(api_url):
    response = requests.get(f"{api_url}/customers", timeout=15)
    response.raise_for_status()
    return pd.DataFrame(response.json()["customers"])


def render_region_chart(customers):
    counts = (
        customers.groupby("region")
        .size()
        .reset_index(name="Müşteri sayısı")
        .rename(columns={"region": "Bölge"})
    )

    chart = (
        alt.Chart(counts)
        .mark_bar(size=14, cornerRadiusEnd=4, color=("#b88cf8" if dark() else ACCENT))
        .encode(
            y=alt.Y("Bölge:N", sort="-x", title=None),
            x=alt.X(
                "Müşteri sayısı:Q",
                title=None,
                axis=alt.Axis(gridColor=("#423a50" if dark() else GRID), tickCount=4),
            ),
            tooltip=[
                alt.Tooltip("Bölge:N"),
                alt.Tooltip("Müşteri sayısı:Q", format=",d"),
            ],
        )
        .properties(background="transparent", height=CHART_HEIGHT)
        .configure_view(strokeWidth=0)
        .configure_axis(domain=False, titleColor="#ded6ee" if dark() else "#334155", ticks=False, labelColor=("#e7def5" if dark() else TEXT))
    )
    st.altair_chart(chart, width="stretch")


def render_risk_chart(api_url):
    try:
        data = load_risk_groups(api_url)
    except requests.RequestException:
        st.warning("Risk dağılımı şu anda alınamıyor.")
        return

    groups = data["groups"]
    if not groups:
        st.info("Gösterilecek risk grubu yok.")
        return

    labels = [
        f"{group['lower_percent']}–{group['upper_percent']}"
        for group in groups
    ]
    counts = pd.DataFrame({
        "Olasılık aralığı": labels,
        "Müşteri sayısı": [group["count"] for group in groups],
    })

    chart = (
        alt.Chart(counts)
        .mark_bar(size=17, cornerRadiusEnd=4, color=("#b88cf8" if dark() else ACCENT))
        .encode(
            x=alt.X(
                "Olasılık aralığı:N",
                sort=labels,
                title="Ayrılma olasılığı (%)",
                axis=alt.Axis(labelAngle=0),
            ),
            y=alt.Y(
                "Müşteri sayısı:Q",
                title=None,
                axis=alt.Axis(gridColor=("#423a50" if dark() else GRID), tickCount=4),
            ),
            tooltip=[
                alt.Tooltip("Olasılık aralığı:N", title="Olasılık aralığı (%)"),
                alt.Tooltip("Müşteri sayısı:Q", format=",d"),
            ],
        )
        .properties(background="transparent", height=CHART_HEIGHT)
        .configure_view(strokeWidth=0)
        .configure_axis(domain=False, titleColor="#ded6ee" if dark() else "#334155", ticks=False, labelColor=("#e7def5" if dark() else TEXT))
    )
    st.altair_chart(chart, width="stretch")


def render_orders_chart(profile):
    periods = ["Önceki 3 ay", "Son 3 ay"]
    orders = pd.DataFrame({
        "Dönem": periods,
        "Sipariş sayısı": [
            profile["orders_prev_3m"],
            profile["orders_last_3m"],
        ],
    })

    base = alt.Chart(orders).encode(
        x=alt.X("Dönem:N", sort=periods, title=None),
        y=alt.Y(
            "Sipariş sayısı:Q",
            title=None,
            scale=alt.Scale(zero=True),
            axis=alt.Axis(gridColor=("#423a50" if dark() else GRID), tickCount=4, format="d"),
        ),
    )
    bars = base.mark_bar(size=24, cornerRadiusEnd=5).encode(
        color=alt.Color(
            "Dönem:N",
            scale=alt.Scale(domain=periods, range=["#bfaed9", ACCENT]),
            legend=None,
        ),
        tooltip=[
            alt.Tooltip("Dönem:N"),
            alt.Tooltip("Sipariş sayısı:Q", format="d"),
        ],
    )
    labels = base.mark_text(dy=-10, color=("#e7def5" if dark() else TEXT), fontWeight="bold").encode(
        text=alt.Text("Sipariş sayısı:Q", format="d"),
    )
    chart = (
        (bars + labels)
        .properties(background="transparent", height=180)
        .configure_view(strokeWidth=0)
        .configure_axis(domain=False, titleColor="#ded6ee" if dark() else "#334155", ticks=False, labelColor=("#e7def5" if dark() else TEXT))
    )
    st.altair_chart(chart, width="stretch")


def render_customer_profile(customers):
    st.subheader("Müşteri profili")
    selected = st.selectbox(
        "Profilini görmek istediğin müşteri",
        customers["customer_id"],
    )
    profile = customers.loc[customers["customer_id"] == selected].iloc[0]
    st.write(f"{profile['city']} · {profile['region']} · {profile['loyalty_segment']}")

    recency, complaints, support = st.columns(3)
    recency.metric("Son alışverişten beri (gün)", profile["recency_days"])
    complaints.metric("Şikâyet sayısı", profile["complaint_count"])
    support.metric("Destek talepleri", profile["support_tickets"])

    with st.container(border=True):
        st.subheader("Son 6 ayın sipariş karşılaştırması")
        render_orders_chart(profile)


def render_portfolio(api_url):
    st.header("Müşteri portföyü")
    st.caption("Sentetik müşteri verisi")

    if st.button("Portföyü yükle", key="load_portfolio", type="primary"):
        st.session_state["portfolio_open"] = True

    if not st.session_state.get("portfolio_open"):
        return

    try:
        with st.spinner("Müşteri kayıtları yükleniyor…"):
            customers = load_customers(api_url)
    except requests.RequestException:
        st.error("Müşteri listesi alınamadı. API sunucusunu kontrol et.")
        return

    if customers.empty:
        st.info("Veri setinde müşteri kaydı bulunamadı.")
        return

    segment_names = {
        "Kayip_Riski": "Kritik",
        "Riskli": "Riskli",
        "Potansiyel": "Standart",
        "Sadik": "Sadık",
        "Sampiyon": "Vazgeçilmez",
    }
    customers = customers.copy()
    customers["loyalty_segment"] = customers["loyalty_segment"].replace(segment_names)
    present = set(customers["loyalty_segment"].dropna())
    ordered = [name for name in segment_names.values() if name in present]
    ordered.extend(sorted(present.difference(ordered)))

    total, regions, churn = st.columns(3, gap="medium")
    total.metric("Toplam müşteri", f"{len(customers):,}".replace(",", "."), border=True)
    regions.metric("Bölge sayısı", customers["region"].nunique(), border=True)
    churn_rate = customers["churn"].mean() * 100
    churn.metric(
        "Geçmiş ayrılma oranı",
        f"%{churn_rate:.1f}".replace(".", ","),
        border=True,
    )

    risks, geography = st.columns(2, gap="medium")

    with risks:
        with st.container(border=True):
            st.subheader("Tahmini risk dağılımı")
            st.caption("Model olasılığına göre müşteri sayısı")
            render_risk_chart(api_url)

    with geography:
        with st.container(border=True):
            st.subheader("Bölge dağılımı")
            st.caption("Bölgelere göre müşteri sayısı")
            render_region_chart(customers)

    st.subheader("Müşteri listesi")
    region_filter, segment_filter, search_filter = st.columns([1, 1, 1.4])
    region = region_filter.selectbox(
        "Bölge", ["Tümü", *sorted(customers["region"].dropna().unique())]
    )
    segment = segment_filter.selectbox(
        "Sadakat segmenti",
        ["Tümü", *ordered],
    )
    search = search_filter.text_input("Müşteri numarası veya şehir ara").strip()

    filtered = customers
    if region != "Tümü":
        filtered = filtered.loc[filtered["region"] == region]
    if segment != "Tümü":
        filtered = filtered.loc[filtered["loyalty_segment"] == segment]
    if search:
        matches_id = filtered["customer_id"].str.contains(
            search, case=False, regex=False, na=False
        )
        matches_city = filtered["city"].str.contains(
            search, case=False, regex=False, na=False
        )
        filtered = filtered.loc[matches_id | matches_city]

    if filtered.empty:
        st.info("Bu filtrelerle eşleşen müşteri yok.")
        return

    count = f"{len(filtered):,}".replace(",", ".")
    st.caption(f"Filtreye uyan müşteri sayısı · {count}")

    table_columns = {
        "customer_id": "Müşteri no",
        "region": "Bölge",
        "city": "Şehir",
        "loyalty_segment": "Sadakat segmenti",
        "tenure_months": "Müşterilik süresi (ay)",
        "orders_last_3m": "Son 3 ay sipariş",
        "spend_last_12m": "Son 12 ay harcama",
    }
    table = filtered[list(table_columns)].rename(columns=table_columns)
    st.dataframe(table, hide_index=True, width="stretch")
    render_customer_profile(filtered)