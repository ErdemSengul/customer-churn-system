import pandas as pd
import streamlit as st
from src.api import load_prediction_data
from src.predict import risk


def render_twin():
    st.header("Müşteri senaryosu")
    st.caption("Gerçek kayıt değişmez. Bu simülasyon modelin girdilere "
               "tepkisini gösterir. Müdahalenin gerçek etkisini ölçmez.")
    cid = st.text_input("Müşteri numarası", "C00005").strip().upper()
    model, data = load_prediction_data()
    current = data.loc[data["customer_id"] == cid, model["raw_feature_cols"]].copy()
    if current.empty:
        st.info("Geçerli bir müşteri numarası gir.")
        return

    scenario = current.copy()
    fields = {
        "support_tickets": "Destek talebi",
        "complaint_count": "Şikâyet",
    }
    if current[list(fields)].isna().any().any():
        st.warning("Bu müşterinin destek veya şikâyet verisi eksik.")
        return

    for col, label in fields.items():
        value = int(current[col].iloc[0])
        scenario[col] = st.number_input(
            label, min_value=0, value=value, step=1, key=f"{cid}_{col}"
        )

    pair = pd.concat([current, scenario], ignore_index=True)
    before, after = model["pipeline"].predict_proba(pair)[:, 1]
    threshold = float(model["threshold"])
    a, b = st.columns(2)
    a.metric("Mevcut risk", f"%{before*100:.2f}")
    a.caption(risk(before, threshold)[0])
    b.metric("Senaryo riski", f"%{after*100:.2f}",
             f"{(after-before)*100:+.2f} yüzde puan", delta_color="inverse")
    b.caption(risk(after, threshold)[0])
    view = pair[list(fields)].rename(columns=fields)
    view.index = ["Mevcut", "Senaryo"]
    st.dataframe(view, width="stretch")
    if st.button("Gerçek değerlere dön"):
        for col in fields:
            st.session_state.pop(f"{cid}_{col}", None)
        st.rerun()
