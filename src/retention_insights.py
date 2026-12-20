"""Yerel model açıklaması ve sentetik kampanya geçmişi."""
from collections import defaultdict
import numpy as np
import pandas as pd
import streamlit as st
from fastapi import HTTPException
from sklearn.linear_model import LogisticRegression
from src.api import load_prediction_data
from src.fashion import LABELS, fmt, pct
from src.generate_synthetic import _dictionary
from src.shopping import plan
from src.visual import banner


def contributions(bundle, data, cid):
    """Exact interventional linear SHAP in log odds, grouped by raw field."""
    pipe = bundle["pipeline"]
    clf = pipe[-1]
    if not isinstance(clf, LogisticRegression) or list(clf.classes_) != [0, 1]:
        raise ValueError("Bu model desteklenmiyor.")
    fields = bundle["raw_feature_cols"]
    x = data[fields]
    idx, = np.flatnonzero(data.customer_id.eq(cid))
    prep = pipe[:-1]
    mean = np.asarray(prep.transform(x).mean(axis=0)).ravel()
    point = prep.transform(x.iloc[[idx]])
    values = point.toarray() if hasattr(point, "toarray") else np.asarray(point)
    weights = clf.coef_[0]
    base = float(clf.intercept_[0] + mean @ weights)
    terms = (values.ravel() - mean) * weights
    grouped = defaultdict(float)
    for key, term in zip(pipe[-2].get_feature_names_out(), terms, strict=True):
        name = key.split("__", 1)[-1].removeprefix("missingindicator_")
        field = max((f for f in fields if name == f or name.startswith(f + "_")),
                    key=len, default=name)
        grouped[field] += float(term)
    score = float(clf.decision_function(point)[0])
    if not np.isclose(base + sum(grouped.values()), score):
        raise ValueError("Katkılar modelle uyuşmuyor.")
    return base, grouped, float(clf.predict_proba(point)[0, 1])


def explain(cid, probability):
    try:
        model, df = load_prediction_data()
        base, parts, pred = contributions(model, df, cid)
        if round(pred, 4) != probability:
            raise ValueError
    except (HTTPException, ValueError, KeyError):
        st.caption("Bu tahmin için model ve veri eşleşmesi doğrulanamadı. Açıklama gösterilmiyor.")
        return
    dictionary = _dictionary()
    with st.container(border=True):
        st.subheader("Bu tahminde neler etkili oldu?")
        st.caption("SHAP · En güçlü 6 etki. Kırmızı riski yükseltir, yeşil düşürür. Çubuk uzunluğu etkinin büyüklüğünü gösterir.")
        top = sorted(parts, key=lambda k: -abs(parts[k]))[:6]
        scale = max(abs(parts[k]) for k in top) or 1
        row = df.loc[df.customer_id.eq(cid)].iloc[0]
        for key in top:
            v = parts[key]
            label = dictionary.get(key, ("", "", key))[2].split(" (")[0]
            val = row.get(key)
            val = "Eksik" if pd.isna(val) else str(val)
            color = "#be414a" if v > 0 else "#047861"
            st.write(f"{label} · {val}  **{v:+.3f}**")
            st.markdown(f'<div style="background:#e8eef2;border-radius:6px;margin-bottom:9px"><div style="width:{100*abs(v)/scale:.2f}%;background:{color};height:7px;border-radius:6px"></div></div>', unsafe_allow_html=True)
        with st.expander("Hesaplama ve tüm etkiler"):
            st.write(f"Referans skor {base:.3f} · Müşteri skoru {base + sum(parts.values()):.3f}")
            st.caption("Lojistik regresyon için her dönüştürülmüş girdinin portföy ortalamasından farkı, katsayısıyla çarpılır. Aynı alana ait etkiler toplanır. Birim log-odds olup yüzde puan değildir. Bu değerler nedensellik göstermez.")
            st.dataframe(pd.DataFrame([{"Alan": dictionary.get(k, ('','',k))[2], "Katkı": v}
                          for k,v in sorted(parts.items(), key=lambda pair: -abs(pair[1]))]), hide_index=True)


def totals(df):
    counts = [int(df[c].sum()) for c in ("campaigns_received", "campaign_opens",
                                         "campaign_clicks", "campaign_conversions")]
    return counts, int((df.campaigns_received > 0).sum()), int((df.campaign_conversions > 0).sum())


def simulate(n, uplift, basket, margin, cost):
    extra = n * uplift / 100
    revenue = extra * basket
    spend = n * cost
    return extra, revenue, spend, revenue * margin / 100 - spend


def campaigns():
    banner("Kampanya takibi", "Son 12 ayın kampanya sonuçlarını incele ve yeni bir teklifin maliyetini dene.")
    try:
        _, data = load_prediction_data()
    except HTTPException:
        st.error("Kampanya geçmişi için veritabanı bağlantısını kontrol et.")
        return
    st.caption("Sentetik geçmiş · Bu veriler asistanın gönderdiği kampanyalar değildir. Tekil kampanya kimliği ve geri kazanım kaydı yok.")
    cats = data.preferred_product.map(LABELS).fillna("Diğer")
    cat = st.selectbox("Tercih edilen kategori", ["Tümü"] + sorted(cats.unique()))
    df = data if cat == "Tümü" else data[cats == cat]
    counts, reached, buyers = totals(df)
    sent = counts[0]
    a,b,c = st.columns(3)
    a.metric("Ulaşılan müşteri", fmt(reached))
    b.metric("Sipariş veren müşteri", fmt(buyers))
    c.metric("Sipariş / gönderim", pct(counts[-1]/sent) if sent else "—")
    for label, n in zip(["Gönderim", "Açılma", "Tıklama", "Siparişe dönüşen"], counts):
        st.progress(min(1., n/sent) if sent else 0., text=f"{label} · {fmt(n)}")
    st.caption("Çubuklar gönderim sayısına göredir. Bir müşteri birden fazla sipariş verebilir.")
    st.divider()
    st.subheader("Yeni teklif simülasyonu")
    st.caption("Yalnızca varsayım · Gönderim yapılmaz. E-posta aboneliğinden çıkanlar ve izin durumu bilinmeyenler aday sayısına dahil edilmez. Gönderim izni ayrıca doğrulanmalıdır.")
    offer = st.selectbox("Asistan önerisi", ["Mevsimlik kombin", "Kişisel indirim", "Beden desteği"])
    eligible = df[df.email_unsubscribed.eq(0)]
    n = sum(plan(row)[0] == offer for row in eligible.itertuples())
    st.write(f"**{fmt(n)} aday müşteri** · {cat}")
    a,b = st.columns(2)
    uplift = a.number_input("Ek sipariş olasılığı (yüzde puan)", 0., 100., 3., .5)
    basket = b.number_input("İndirim sonrası sepet (TL)", 0., value=1000.)
    margin = a.number_input("İndirim sonrası katkı marjı (%)", 0., 100., 30.)
    cost = b.number_input("Kişi başı iletişim maliyeti (TL)", 0., value=5.)
    results = simulate(n, uplift, basket, margin, cost)
    for col, label, val in zip(st.columns(4), ["Ek sipariş", "Ek ciro (TL)", "Maliyet (TL)", "Net katkı (TL)"], results):
        col.metric(label, fmt(val, 2))
    st.caption("Kişi başına en fazla bir ek sipariş varsayılır. Net katkı, ek cironun katkı marjıyla çarpımından iletişim maliyetinin çıkarılmasıyla hesaplanır. Gerçek etkiyi ölçmek için teklifi almayan benzer bir kontrol grubu gerekir.")
