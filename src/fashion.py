"""Hazır giyim portföyü. Her müşteri bir tercih grubunda yer alır."""
from time import monotonic

import altair as alt
import pandas as pd
import streamlit as st
from src.appearance import dark
from fastapi import HTTPException

from src.api import load_prediction_data
from src.config import BEST_MODEL_PATH
from src.visual import banner

LABELS = dict(tisort="Tişört", pantolon="Pantolon", jean="Jean",
    sweatshirt="Sweatshirt", kazak="Kazak", gomlek_bluz="Gömlek ve bluz",
    ic_giyim_corap="İç giyim ve çorap", mont_kaban="Mont ve kaban",
    spor_giyim="Spor giyim", elbise="Elbise", hirka="Hırka",
    sort_bermuda="Şort ve bermuda", ceket_blazer="Ceket ve blazer",
    atki_bere_eldiven="Atkı, bere ve eldiven", etek="Etek")


def fmt(n, decimals=0):
    return f"{n:,.{decimals}f}".translate(str.maketrans(",.", ".,"))


def pct(n):
    return "%" + fmt(100*n, 1)


@st.cache_data(show_spinner=False, max_entries=2)
def load_view(minute, model_version):
    model, raw = load_prediction_data()
    df = raw[["customer_id", "region", "preferred_product", "snapshot_date",
              "spend_last_12m", "return_rate", "orders_last_3m",
              "orders_prev_3m", "support_tickets", "complaint_count"]].copy()
    df["category"] = df.preferred_product.map(LABELS).fillna("Diğer")
    df["score"] = model["pipeline"].predict_proba(raw[model["raw_feature_cols"]])[:, 1]
    df["flag"] = df.score >= model["threshold"]
    return df, float(model["threshold"])


def summarize(df):
    return df.groupby("category", as_index=False).agg(
        people=("customer_id", "size"), flagged=("flag", "sum"),
        risk=("score", "mean"), spend=("spend_last_12m", "sum"),
        returns=("return_rate", "mean")).sort_values("flagged", ascending=False)


def chart(summary, field, title, color, limit):
    part = summary.nlargest(limit, field).copy()
    part["label"] = part[field].map(pct if field == "risk" else fmt)
    scale = alt.Scale(domain=[0, max(float(part[field].max()) * 1.32, 0.01)])
    base = alt.Chart(part).encode(
        y=alt.Y("category:N", sort="-x", title=None,
                axis=alt.Axis(domain=False, ticks=False, labelLimit=145, labelPadding=9, labelColor="#e3dcef" if dark() else "#40354f")),
        x=alt.X(field + ":Q", title=None, scale=scale, axis=None),
        tooltip=[alt.Tooltip("category:N", title="Tercih"),
                 alt.Tooltip("people:Q", title="Müşteri"),
                 alt.Tooltip("flagged:Q", title="Eşik üstü"),
                 alt.Tooltip("risk:Q", title="Ort. risk", format=".1%")])
    bars = base.mark_bar(size=12, cornerRadiusEnd=6, cornerRadiusTopLeft=6, cornerRadiusBottomLeft=6).encode(
        color=alt.condition(alt.datum.category == part.iloc[0]["category"], alt.value(color),
                            alt.value("#c3aae8" if field == "flagged" else "#edb0ac")))
    numbers = base.mark_text(align="left", dx=6, color="#f3edff" if dark() else "#302640").encode(text="label:N")
    with st.container(border=True, key="chart_"+field):
        st.markdown(f'<div class="chart-head">{title}<span>İlk {len(part)} grup</span></div>', unsafe_allow_html=True)
        st.altair_chart((bars + numbers).properties(height=30*len(part),background="transparent")
                        .configure_view(strokeWidth=0), width="stretch")


def render_fashion(detail=False):
    try:
        df, threshold = load_view(int(monotonic() // 60), BEST_MODEL_PATH.stat().st_mtime_ns)
    except (HTTPException, OSError):
        st.error("Portföy yüklenemedi. PostgreSQL bağlantısını ve kayıtlı modeli kontrol et.")
        return
    stamp = pd.to_datetime(df.snapshot_date).max().strftime("%d.%m.%Y")
    banner("Kategori analizi" if detail else "Müşteri görünümü",
           "Ürün tercihine göre alışveriş sıklığını ve müşteri riskini incele." if detail else
           "Hangi müşteri grupları önümüzdeki 90 gün içinde alışverişi bırakabilir?", stamp)
    c1, c2 = st.columns(2 if detail else [1, 1.7])
    region = c1.selectbox("Bölge", ["Tüm bölgeler"] + sorted(df.region.dropna().unique()),
                          key="fashion_region_" + str(detail))
    if region != "Tüm bölgeler":
        df = df[df.region == region]
    if detail:
        category = c2.selectbox("En çok tercih edilen kategori", sorted(df.category.unique()))
        df = df[df.category == category]
    else:
        c2.markdown(f'<div class="threshold">Öncelikli inceleme eşiği <b>%{fmt(threshold*100, 2)} ve üzeri</b></div>',unsafe_allow_html=True)
    cards = st.columns(4)
    for n, (col, title, val) in enumerate(zip(cards,
            ["Toplam müşteri", "Öncelikli müşteri", "Ortalama risk", "Ort. iade oranı"],
            [fmt(len(df)), fmt(df.flag.sum()), pct(df.score.mean()), pct(df.return_rate.mean())])):
        with col.container(key=f"kpi_{n}"):
            st.metric(title, val)
    if not detail:
        summary = summarize(df)
        left, right = st.columns(2)
        with left:
            chart(summary, "flagged", "Öncelikli müşteri sayısı", "#7549bb", 7)
        with right:
            chart(summary, "risk", "Ortalama risk", "#b34d68", 7)
        top = summary.iloc[0]
        highest = summary.nlargest(1,"risk").iloc[0]
        st.markdown(f'<div class="insight"><b>{top.category}</b> grubunda {fmt(top.flagged)} müşteri inceleme eşiğine ulaşıyor. '
                    f'En yüksek ortalama risk <b>{highest.category}</b> grubunda ({pct(highest.risk)}).</div>',unsafe_allow_html=True)
        st.subheader("Tüm tercih grupları")
        show = summary.copy()
        for k in ["risk", "returns"]:
            show[k] = (100*show[k]).round(2)
        show["spend"] = show.spend.round(2)
        show.columns = ["Tercih", "Müşteri", "Eşiğe ulaşan", "Ort. risk (%)",
                        "Grubun 12 aylık harcaması (TL)", "Ort. iade (%)"]
    else:
        st.subheader("İnceleme listesi")
        only = st.checkbox("Yalnızca öncelikli müşterileri göster", value=True)
        selected = df[df.flag] if only else df
        show = selected.sort_values("score", ascending=False).copy()
        show["review"] = "Alışveriş sıklığını incele"
        show.loc[show.orders_last_3m < show.orders_prev_3m, "review"] = "Sipariş düşüşünü incele"
        show.loc[(show.support_tickets > 0) | (show.complaint_count > 0), "review"] = "Destek geçmişini kontrol et"
        show["score"] = (show.score*100).round(2)
        show = show[["customer_id", "score", "orders_prev_3m", "orders_last_3m",
                     "spend_last_12m", "review"]]
        show.columns = ["Müşteri no", "Risk (%)", "Önceki 3 ay", "Son 3 ay",
                        "12 aylık harcama (TL)", "İlk kontrol"]
        st.caption(f"{fmt(len(show))} müşteri · Sipariş adetleri son iki üç aylık dönemi karşılaştırır.")
    st.caption("Gruplar en çok tercih edilen ürüne göre belirlenir. Harcama ve iade oranı tüm ürünleri kapsar.")
    st.dataframe(show, hide_index=True, width="stretch")
    st.download_button("Tabloyu indir", show.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                       file_name="kategori-detayi.csv" if detail else "tercih-gruplari.csv",
                       mime="text/csv", on_click="ignore")
