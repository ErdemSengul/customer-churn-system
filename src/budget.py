import pandas as pd
import requests
import streamlit as st


def render_budget(api_url):
    st.header("Bütçe simülasyonu")
    st.caption(
        "Son 12 aylık harcamayı gelecek 12 ay için yaklaşık gelir olarak "
        "kullanır. Marj ve risk düşüşü senaryo varsayımlarıdır. "
        "Bu ekran ödeme veya müşteri iletişimi başlatmaz."
    )
    a, b = st.columns(2)
    budget = a.number_input("Toplam bütçe (TL)", 0, 10000000, 50000, 1000)
    cost = b.number_input("Kişi başı maliyet (TL)", 1, 100000, 100, 10)
    margin = a.slider("Katkı marjı (%)", 0, 100, 30)
    effect = b.slider("Varsayılan risk düşüşü (yüzde puan)", 0, 40, 5)
    minimum = st.slider("En düşük müşteri riski (%)", 0, 100, 70)

    try:
        customers = requests.get(f"{api_url}/customers", timeout=20)
        customers.raise_for_status()
        risks = requests.get(f"{api_url}/risk-groups", timeout=20)
        risks.raise_for_status()
        spend = {r["customer_id"]: r["spend_last_12m"]
                 for r in customers.json()["customers"]}
        groups = risks.json()["groups"]
    except requests.RequestException:
        st.error("Müşteri ve risk verileri alınamadı.")
        return

    rows = []
    for group in groups:
        for item in group["customers"]:
            cid = item["customer_id"]
            p = item["churn_probability"]
            amount = spend.get(cid)
            if amount is None or p < minimum / 100:
                continue
            reduction = min(p, effect / 100)
            net = amount * (margin / 100) * reduction - cost
            if net > 0:
                rows.append({
                    "Müşteri": cid,
                    "Risk (%)": p * 100,
                    "Son 12 ay (TL)": amount,
                    "Beklenen net katkı (TL)": net,
                })

    rows.sort(key=lambda r: r["Beklenen net katkı (TL)"], reverse=True)
    chosen = rows[:budget // cost]
    total = sum(r["Beklenen net katkı (TL)"] for r in chosen)
    used = len(chosen) * cost
    a, b, c = st.columns(3)
    a.metric("Seçilen müşteri", len(chosen))
    b.metric("Planlanan maliyet", f"{used} TL")
    c.metric("Tahmini net katkı", f"{total:.2f} TL")
    st.caption(f"Pozitif katkılı aday sayısı {len(rows)} · Kalan bütçe {budget-used} TL")
    if chosen:
        st.dataframe(pd.DataFrame(chosen).round(2), hide_index=True,
                     width="stretch")
    else:
        st.info("Bu varsayımlarla bütçeye uyan pozitif katkılı aday yok.")
    with st.expander("Hesap nasıl yapılıyor?"):
        st.write("Net katkı = yıllık harcama × katkı marjı × risk düşüşü − aksiyon maliyeti.")
        st.write("Risk düşüşü mevcut riski aşamaz. Kişi başı maliyet eşit olduğu için "
                 "pozitif katkılı adaylar en yüksek katkıdan başlayarak seçilir.")
