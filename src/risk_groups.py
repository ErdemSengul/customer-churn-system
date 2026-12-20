from urllib.parse import quote

import altair as alt
import pandas as pd
import requests
import streamlit as st
from src.appearance import dark

RISK_COLORS = {
    "Düşük": "green",
    "İzlenmeli": "blue",
    "Yüksek": "orange",
    "Kritik": "red",
}


@st.cache_data(ttl=60, show_spinner=False)
def load_risk_groups(api_url):
    response = requests.get(f"{api_url}/risk-groups", timeout=15)
    response.raise_for_status()
    return response.json()


def format_count(value):
    return "—" if value is None else str(value)


def render_customer_detail(api_url, customer_id):
    st.subheader(f":material/person_search: Müşteri {customer_id}")

    if not st.button(
        "Bu müşteriyi incele",
        key=f"inspect_risk_customer_{customer_id}",
        type="primary",
        width="stretch",
    ):
        return

    try:
        with st.spinner("Müşteri tahmini hazırlanıyor…"):
            response = requests.get(
                f"{api_url}/predict/{quote(customer_id, safe='')}",
                timeout=10,
            )
            response.raise_for_status()
            result = response.json()
    except requests.RequestException:
        st.error("Müşteri sonucu alınamadı. API sunucusunu kontrol et.")
        return

    probability = result["churn_probability"] * 100
    risk = result["risk_level"]
    color = RISK_COLORS.get(risk, "gray")

    score, level = st.columns([2, 1])
    score.metric("Ayrılma olasılığı", f"%{probability:.2f}".replace(".", ","))
    level.caption("Risk seviyesi")
    level.markdown(f":{color}-badge[{risk}]")

    signals = result.get("signals")
    if signals:
        st.markdown("**Müşteri sinyalleri**")
        previous = format_count(signals["orders_prev_3m"])
        recent = format_count(signals["orders_last_3m"])
        days = format_count(signals["recency_days"])
        tickets = format_count(signals["support_tickets"])

        st.write(f"**Siparişler (önceki 3 ay → son 3 ay):** {previous} → {recent}")
        st.write(f"**Son alışverişten bu yana geçen gün:** {days}")
        st.write(f"**Destek talepleri:** {tickets}")

    recommendation = result.get("recommendation")
    if recommendation:
        st.markdown("**Önerilen aksiyon**")
        st.write(recommendation["action"])
        st.caption(recommendation["reason"])
        if recommendation.get("team"):
            st.markdown("**Önerilen sorumlu ekip**")
            st.write(recommendation["team"])
            st.markdown("**İlk inceleme süresi**")
            st.write(recommendation["review_within"])
            st.markdown("**Takip adımı**")
            st.write(recommendation["follow_up"])



def six_groups(groups):
    limits = [0, 10, 30, 50, 70, 90, 100]
    result = []
    for low, high in zip(limits, limits[1:]):
        rows = [
            row for group in groups
            if low <= group["lower_percent"] < high
            for row in group["customers"]
        ]
        result.append({
            "lower_percent": low,
            "upper_percent": high,
            "customers": rows,
            "count": len(rows),
        })
    return result

def render_risk_groups(api_url):
    st.subheader("Ayrılma olasılığına göre müşteriler")
    st.caption("Gruplar, modelin tahmin ettiği ayrılma olasılığına göre oluşturulur.")

    if st.button("Risk gruplarını yükle", key="load_risk_groups"):
        st.session_state["risk_groups_open"] = True

    if not st.session_state.get("risk_groups_open"):
        return

    try:
        with st.spinner("Risk grupları hazırlanıyor…"):
            data = load_risk_groups(api_url)
    except requests.RequestException:
        st.error("Risk grupları alınamadı. API sunucusunu kontrol et.")
        return

    mode = st.radio(
        "Portföy görünümü", ["6 grup", "10 grup"],
        horizontal=True, key="portfolio_group_count"
    )
    if mode == "6 grup":
        data = {**data, "groups": six_groups(data["groups"])}
        st.caption("Bu aralıklar portföyü filtreler. Müşteri kararları değişmez.")

    groups = {
        f"%{group['lower_percent']:02d}–{group['upper_percent']:02d}": group
        for group in data["groups"]
    }
    if not groups:
        st.info("Gösterilecek risk grubu yok.")
        return

    labels = list(groups)
    default_index = labels.index("%40–50") if "%40–50" in groups else 0

    st.metric("Puanlanan müşteri", f"{data['total']:,}".replace(",", "."))
    selected = st.selectbox("Risk aralığı", labels, index=default_index)

    chart_data = pd.DataFrame({
        "Risk aralığı": labels,
        "Müşteri sayısı": [groups[label]["count"] for label in labels],
        "Seçili": [label == selected for label in labels],
    })
    chart = (
        alt.Chart(chart_data)
        .mark_bar(size=24, cornerRadiusEnd=5)
        .encode(
            x=alt.X("Risk aralığı:N", sort=labels, title=None),
            y=alt.Y(
                "Müşteri sayısı:Q",
                axis=alt.Axis(gridColor="#423a50" if dark() else "#E2E8F0", tickCount=4),
            ),
            color=alt.condition(
                alt.datum["Seçili"],
                alt.value("#7041b6"),
                alt.value("#ddd3ed"),
            ),
            tooltip=[
                alt.Tooltip("Risk aralığı:N"),
                alt.Tooltip("Müşteri sayısı:Q", format=",d"),
            ],
        )
        .properties(background="transparent", height=260)
        .configure_view(strokeWidth=0)
        .configure_axis(domain=False, titleColor="#ded6ee" if dark() else "#334155", labelColor="#e7def5" if dark() else "#334155")
    )
    st.altair_chart(chart, width="stretch")

    group = groups[selected]
    count = f"{group['count']:,}".replace(",", ".")
    st.subheader(f"{selected} aralığındaki müşteriler")
    st.caption(f"Bu aralıkta {count} müşteri var.")

    if not group["customers"]:
        st.info("Bu aralıkta müşteri bulunmuyor.")
        return

    table = (
        pd.DataFrame(group["customers"])
        .sort_values("churn_probability", ascending=False)
        .reset_index(drop=True)
    )
    table["churn_probability"] *= 100

    export_table = table[["customer_id", "churn_probability"]].rename(columns={
        "customer_id": "Müşteri no",
        "churn_probability": "Ayrılma olasılığı (%)",
    })
    csv_data = export_table.to_csv(
        index=False,
        sep=";",
        decimal=",",
        float_format="%.2f",
    ).encode("utf-8-sig")
    lower = group["lower_percent"]
    upper = group["upper_percent"]

    st.download_button(
        "Seçili grubu CSV indir",
        data=csv_data,
        file_name=f"risk-grubu-{lower}-{upper}.csv",
        mime="text/csv",
        icon=":material/download:",
        on_click="ignore",
    )

    list_column, detail_column = st.columns([3, 2], gap="large")

    with list_column:
        st.caption("Detayını görmek için bir müşteri satırı seç.")
        event = st.dataframe(
            table,
            key=f"risk_customers_{selected}",
            on_select="rerun",
            selection_mode="single-row",
            column_config={
                "customer_id": "Müşteri no",
                "churn_probability": st.column_config.NumberColumn(
                    "Ayrılma olasılığı (%)",
                    format="%.2f",
                ),
            },
            hide_index=True,
            width="stretch",
            height=340,
        )

    with detail_column:
        with st.container(border=True):
            if event.selection.rows:
                customer_id = table.iloc[event.selection.rows[0]]["customer_id"]
                render_customer_detail(api_url, customer_id)
            else:
                st.subheader(":material/person_search: Müşteri detayı")
                st.caption("Soldaki tablodan bir müşteri seç.")