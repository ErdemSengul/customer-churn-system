import numpy as np
import streamlit as st
from src.api import load_prediction_data


def render_bug_impact():
    st.header("Ödeme hatasının müşteri kaybına etkisi")
    st.caption("Model mevcut riski hesaplar. Hatayla karşılaşma oranı ve "
               "risk artışı varsayımdır. Gerçek hata kaydı kullanılmaz.")
    m, d = load_prediction_data()
    names = {
        "kredi_karti": "Kredi kartı",
        "dijital_cuzdan": "Dijital cüzdan",
        "kapida_odeme": "Kapıda ödeme",
        "havale": "Havale",
    }
    method = st.selectbox("Ödeme yöntemi", list(names), format_func=names.get)
    share = st.slider("Hatayla karşılaşanlar (%)", 0, 100, 20) / 100
    increase = st.slider("Etkilenenlerde risk artışı (yüzde puan)", 0, 40, 5) / 100

    x = d[d.payment_method == method]
    if x.empty:
        st.info("Bu ödeme yöntemiyle kayıtlı müşteri yok.")
        return
    p = m["pipeline"].predict_proba(x[m["raw_feature_cols"]])[:, 1]
    delta = np.minimum(increase, 1 - p) * share
    revenue = (delta * x.spend_last_12m).sum()

    st.subheader(f"{names[method]} grubunda {len(x)} müşteri")
    a, b, c = st.columns(3)
    a.metric("Etkilenmesi beklenen", f"{len(x)*share:.0f}")
    b.metric("Beklenen ek müşteri kaybı", f"{delta.sum():.2f}")
    c.metric("Risk altındaki yıllık ciro", f"{revenue:.2f} TL")

    st.subheader("Grubun ortalama ayrılma riski")
    left, right = st.columns(2)
    left.metric("Mevcut durum", f"%{p.mean()*100:.2f}")
    right.metric("Hata senaryosu", f"%{(p+delta).mean()*100:.2f}",
                 f"{delta.mean()*100:+.2f} yüzde puan", delta_color="inverse")
    st.caption("Her müşterinin hatayla karşılaşma olasılığı eşit kabul edilir. "
               "Risk %100 ile sınırlıdır. Yıllık ciro hesabı son 12 aylık "
               "harcamaya dayanır. Hesaplanan tutar gerçekleşmiş zarar değildir.")
    missing = int(x.spend_last_12m.isna().sum())
    if missing:
        st.warning(f"Harcaması eksik {missing} müşteri ciro hesabına katılmadı.")

    st.subheader("Yayın riski değerlendirmesi")
    from src.data_loader import get_connection
    with get_connection() as conn:
        saved_loss, saved_rev = conn.execute(
            "SELECT loss_limit, revenue_limit FROM churnshield_release_limits WHERE id=1"
        ).fetchone()
    st.caption("Kaydedilen sınırlar tüm panel kullanıcıları için geçerlidir. Bu öneri yayını otomatik durdurmaz.")
    max_loss = st.number_input("Ek müşteri kaybı sınırı", min_value=0, value=saved_loss, key="gate_loss")
    max_rev = st.number_input("Yıllık ciro riski sınırı (TL)", min_value=0, value=saved_rev, key="gate_rev")
    if st.button("Sınırları kaydet", key="save_limits"):
        with get_connection() as conn:
            conn.execute(
                "UPDATE churnshield_release_limits SET loss_limit=%s, revenue_limit=%s WHERE id=1",
                (max_loss, max_rev),
            )
        st.info("Yayın sınırları kaydedildi.")
    elif (max_loss, max_rev) != (saved_loss, saved_rev):
        st.caption("Kaydedilmemiş sınırlarla önizleme yapıyorsun.")
    reasons = []
    if delta.sum() > max_loss:
        reasons.append("Ek müşteri kaybı sınırı aşıldı.")
    if revenue > max_rev:
        reasons.append("Ciro riski sınırı aşıldı.")
    if missing:
        reasons.append("Harcama verisi eksik.")
    if reasons:
        st.warning("Yayını beklet · " + " ".join(reasons))
    else:
        st.success("Senaryo sınırlar içinde. Teknik onay ayrıca gerekli.")

    st.divider()
    st.subheader("Düzeltme öncesi ve sonrası")
    st.caption("Sadece hatayla karşılaşma oranı değişir. "
               "Etkilenen kişi başına risk artışı sabit tutulur.")
    after_share = st.slider(
        "Düzeltme sonrası hatayla karşılaşanlar (%)", 0, 100, 5
    ) / 100
    after_delta = np.minimum(increase, 1 - p) * after_share
    after_revenue = (after_delta * x.spend_last_12m).sum()

    def scenario(label, rate, values, amount):
        if missing:
            status = "Eksik veri · incele"
        elif values.sum() > max_loss or amount > max_rev:
            status = "Yayını beklet"
        else:
            status = "Sınırlar içinde"
        return {
            "Senaryo": label,
            "Karşılaşma": f"%{rate*100:.0f}",
            "Ek kayıp": f"{values.sum():.2f}",
            "Yıllık ciro riski": f"{amount:.2f} TL",
            "Öneri": status,
        }

    st.table([
        scenario("Önce", share, delta, revenue),
        scenario("Sonra", after_share, after_delta, after_revenue),
    ])
    st.write(
        f"Beklenen ek kayıptaki değişim: {after_delta.sum()-delta.sum():+.2f} müşteri"
    )
    st.write(f"Ciro riskindeki değişim: {after_revenue-revenue:+.2f} TL")
    st.caption("Eksi değer riskin azaldığını gösterir. "
               "Bu sonuç gerçek bir düzeltmenin ölçülmüş etkisi değildir.")
