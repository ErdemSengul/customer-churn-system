"""Salt okunur alışveriş önerileri. Gönderim veya kupon üretimi yapmaz."""
from html import escape
from math import ceil
import pandas as pd
import streamlit as st
from fastapi import HTTPException
from src.api import load_prediction_data
from src.fashion import LABELS, pct
from src.visual import banner


def complement(row):
    pair = {"mont_kaban": "Atkı, bere ve eldiven", "jean": "Kazak",
            "pantolon": "Gömlek ve bluz", "etek": "Hırka",
            "spor_giyim": "Sweatshirt", "sort_bermuda": "Tişört"}
    extra = pair.get(row.top_season_product, "Jean")
    return extra



def kombin_sepeti(row, category):
    cid = str(row.customer_id)
    ana = LABELS.get(row.top_season_product, category)
    ikinci = complement(row)
    fiyatlar = {
        "Mont ve kaban": ("Yün karışımlı kaban", 2490),
        "Atkı, bere ve eldiven": ("Örgü aksesuar seti", 490),
        "Jean": ("Düz kesim jean", 990),
        "Kazak": ("Bisiklet yaka kazak", 790),
        "Tişört": ("Pamuklu tişört", 390),
        "Pantolon": ("Düz paça pantolon", 1090),
        "Gömlek ve bluz": ("Poplin gömlek", 890),
        "Hırka": ("Düğmeli hırka", 850),
        "Sweatshirt": ("Kapüşonlu sweatshirt", 890),
        "Etek": ("Pileli midi etek", 790),
        "Elbise": ("Midi elbise", 1290),
        "Spor giyim": ("Jogger pantolon", 740),
        "Şort ve bermuda": ("Keten bermuda", 650),
        "Ceket ve blazer": ("Klasik blazer", 1590),
        "İç giyim ve çorap": ("Pamuklu çorap seti", 240),
    }
    renkler = {
        "Klasik": [("Lacivert", "#203653"), ("Krem", "#F0E4CD")],
        "Doğal": [("Haki", "#59694E"), ("Kum", "#D5B894")],
        "Modern": [("Antrasit", "#373C43"), ("Bordo", "#862D48")],
    }
    st.caption("ÖRNEK KOLEKSİYON · Fiyatlar temsilidir")
    stil = st.radio("Renk uyumu", list(renkler),
                    horizontal=True, key="stil_" + cid)
    secim = []
    for i, grup in enumerate((ana, ikinci)):
        ad, fiyat = fiyatlar.get(grup, (grup, 750))
        renk, kod = renkler[stil][i]
        rol = "Ana parça" if i == 0 else "Tamamlayıcı"
        with st.container(border=True):
            st.markdown(f"**{rol}** · {grup}")
            st.markdown(
                f'<div style="background:{kod};height:30px;'
                'border-radius:8px;margin-bottom:8px"></div>',
                unsafe_allow_html=True,
            )
            if st.checkbox(f"{ad} · {renk} · {fiyat} TL",
                           value=True, key=f"parca_{cid}_{stil}_{i}"):
                secim.append((ad, renk, fiyat))
    toplam = sum(item[2] for item in secim)
    st.metric(f"Seçilen {len(secim)} parça", f"{toplam:,} TL".replace(",", "."))
    key = "ornek_sepet_" + cid
    if st.button("Seçimi sepete ekle", type="primary",
                 disabled=not secim, key="ekle_" + cid):
        sepet = st.session_state.setdefault(key, [])
        for item in secim:
            if item not in sepet:
                sepet.append(item)
        st.success("Seçtiğin parçalar örnek sepette.")
    sepet = st.session_state.get(key, [])
    if sepet:
        st.divider()
        st.subheader("Önizleme sepeti")
        for ad, renk, fiyat in sepet:
            st.write(f"{ad} · {renk} — {fiyat} TL")
        tutar = sum(item[2] for item in sepet)
        st.markdown(f"**Sepet toplamı · {tutar:,} TL**".replace(",", "."))
        st.button("Sepeti boşalt", key="bosalt_" + cid,
                  on_click=st.session_state.pop, args=(key, None))
    st.caption("Sepet bu oturuma özeldir. Sipariş veya ödeme oluşturulmaz.")


@st.dialog("Sana özel öneri")
def show_details(row, title):
    category = LABELS.get(row.preferred_product, "Giyim")
    st.subheader(title)
    if title == "Mevsimlik kombin":
        kombin_sepeti(row, category)
    elif title == "Kişisel indirim":
        st.write(f"{category} · Örnek %10 indirim")
        price = st.number_input("Örnek ürün fiyatı (TL)", min_value=0, value=1000, step=50)
        st.metric("İndirimli fiyat", f"{price * .90:.2f} TL")
        st.caption("Bu hesaplama kupon oluşturmaz.")
    else:
        st.write(f"{category} için beden rehberi")
        st.write("Üzerine iyi oturan benzer bir ürünü düz zemine ser. Bel ve kalça genişliğini ya da üst giyimde göğüs genişliğini ölç. Ürünün ölçü tablosuyla karşılaştır.")
    st.caption("Örnek mağaza deneyimi · Canlı ürün kataloğu bağlı değil.")


def plan(row):
    category = LABELS.get(row.preferred_product, "Giyim")
    season = LABELS.get(row.top_season_product, category)
    days = row.avg_days_between_orders
    wait = None if pd.isna(days) else max(0, ceil(days - row.recency_days))
    when = ("Sonraki ziyarette" if wait is None else
            "Şimdi" if not wait else f"{wait} gün sonra")
    if row.return_count >= 2 and row.return_rate >= .20:
        title = "Beden desteği"
        reason = f"{int(row.return_count)} iade var. İade oranı {pct(row.return_rate)}. İade nedeni bilinmiyor."
        message = f"{category} seçerken kalıp konusunda kararsız mısın? Kendi ölçülerini beden tablosuyla karşılaştırmana yardımcı olalım."
        action = "Beden rehberini incele"
        when = "Ürün sayfasına geldiğinde"
    elif row.discount_order_ratio >= .60:
        title = "Kişisel indirim"
        reason = f"Siparişlerin {pct(row.discount_order_ratio)} kadarı indirimli. Teklif için önce kâr marjını kontrol et."
        message = f"{category} seçkinde sana özel %10 indirimle favorilerini keşfet."
        action = "Seçkiyi görüntüle"
    else:
        title = "Mevsimlik kombin"
        extra = complement(row)
        reason = f"Tercih ettiği kategori {category}. Bu sezon en olası seçim {season}."
        message = f"{season} seçkimizle yeni bir kombin dene. Tamamlayıcı önerimiz: {extra}."
        action = "Kombini keşfet"
    return title, reason, message, action, when


def render_shopping():
    banner("Alışveriş asistanı", "Müşterinin alışveriş alışkanlıklarına göre bir teklif hazırla ve telefonda nasıl görüneceğini incele.")
    try:
        _, data = load_prediction_data()
    except HTTPException:
        st.error("Müşteriler yüklenemedi. PostgreSQL bağlantısını kontrol et.")
        return
    cid = st.text_input("Müşteri numarası", "C00001", key="shop_id").strip().upper()
    match = data[data.customer_id == cid]
    if match.empty:
        st.warning("Müşteri bulunamadı. Numarayı kontrol et.")
        return
    row = match.iloc[0]
    title, reason, message, action, when = plan(row)
    left, right = st.columns([1.15, 1], gap="large")
    with left:
        st.caption(f"{cid}  ·  {row.snapshot_date} tarihli profil")
        st.subheader(title)
        st.write(reason)
        st.markdown(f"**Gösterim zamanı** · {when}")
        if title != "Beden desteği":
            st.caption(f"Son alışveriş {int(row.recency_days)} gün önce. Ortalama sipariş aralığı " +
                       (f"{row.avg_days_between_orders:.0f} gün." if pd.notna(row.avg_days_between_orders) else "bilinmiyor."))
        if pd.isna(row.email_unsubscribed) or row.email_unsubscribed:
            st.info("E-posta önerilmez. Yalnızca mağaza içi önizleme.")
        if title == "Kişisel indirim":
            st.caption("Örnek oran %10. Aktif indirim veya kupon oluşturulmadı.")
        draft = st.text_area("Mesaj taslağı", message, key=f"draft_{cid}_{title}", max_chars=220)
    with right:
        st.caption("TELEFON ÖNİZLEMESİ  ·  MAĞAZA UYGULAMASI")
        st.markdown("""
<style>
.st-key-shopphone {max-width:345px;margin:auto;border:7px solid #241735;border-radius:34px;background:linear-gradient(145deg,#422464,#874c87);padding:22px 16px 30px;}
.st-key-shopphone button {background:#fff9ff!important;color:#462660!important;border:none!important;}
.st-key-shopphone button p {color:#462660!important;}
.st-key-shopphone button:hover {background:#eedfff!important;}
</style>""", unsafe_allow_html=True)
        with st.container(key="shopphone"):
            st.markdown(f"""
<div style="margin:0 auto 24px;width:72px;height:6px;background:#180f26;border-radius:8px"></div>
<div style="letter-spacing:3px;font-size:11px;margin:18px 6px;color:white">CHURNSHIELD · STİL</div>
<div class="shop-message" style="background:#f8faf9;color:#362444;padding:21px;border-radius:19px">
<strong style="font-size:20px">{escape(title)}</strong>
<div style="margin:16px 0;overflow-wrap:anywhere;white-space:pre-wrap">{escape(draft.strip() or 'Mesaj taslağı boş.')}</div></div>
""", unsafe_allow_html=True)
            if st.button(action, key=f"shop_action_{cid}", width="stretch"):
                show_details(row, title)
    st.caption("Kural tabanlı önizleme · Zamanlama profil tarihine göredir. Taslak kaydedilmez, bildirim gönderilmez.")
    with st.expander("Öneri nasıl seçildi?"):
        st.write("En az iki iade ve %20 iade oranında önce beden desteği önerilir. Diğer müşterilerde indirimli sipariş payı en az %60 ise indirim, aksi halde mevsimlik kombin gösterilir. Bunlar örnek kurallardır. Ürün stoğu ve kampanya etkisi doğrulanmadı.")
