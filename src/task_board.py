import requests
import streamlit as st
from urllib.parse import quote
from src.data_loader import get_connection


def render_tasks(api_url):
    st.header("Görevler")
    st.caption("İlk inceleme süresi görevin açıldığı anda başlar.")
    with st.form("new_task"):
        cid = st.text_input("Müşteri numarası", placeholder="C00005").strip().upper()
        create = st.form_submit_button("Öneriden görev oluştur")

    if create and not cid:
        st.warning("Müşteri numarası gir.")
    elif create:
        try:
            res = requests.get(
                f"{api_url}/predict/{quote(cid, safe='')}", timeout=10
            )
            res.raise_for_status()
            record = res.json()
            plan = record["recommendation"]
            hours = {"4 saat": 4, "24 saat": 24, "3 gün": 72, "30 gün": 720}
            duration = hours[plan["review_within"]]
            with get_connection() as conn:
                created = conn.execute("""
                    INSERT INTO churnshield_tasks
                    (customer_id, team, action, follow_up, due_at)
                    VALUES (%s, %s, %s, %s, now() + %s * interval '1 hour')
                    ON CONFLICT DO NOTHING RETURNING id
                """, (record["customer_id"], plan["team"], plan["action"],
                      plan["follow_up"], duration)).fetchone()
            if created:
                st.success(f"Görev oluşturuldu · {plan['team']}")
            else:
                st.info("Bu müşterinin zaten açık bir görevi var.")
        except (requests.RequestException, KeyError):
            st.error("Müşteri veya aksiyon planı alınamadı. API’yi kontrol et.")

    with get_connection() as conn:
        rows = conn.execute("""
            SELECT id, customer_id, team, action, follow_up,
                   due_at AT TIME ZONE 'Europe/Istanbul',
                   due_at < now()
            FROM churnshield_tasks
            WHERE completed_at IS NULL ORDER BY due_at
        """).fetchall()
        done = conn.execute("""
            SELECT count(*) FROM churnshield_tasks
            WHERE completed_at IS NOT NULL
        """).fetchone()[0]

    a, b, c = st.columns(3)
    a.metric("Açık görev", len(rows))
    b.metric("Süresi geçen", sum(row[-1] for row in rows))
    c.metric("Tamamlanan", done)

    for task_id, customer, team, action, follow, due, late in rows:
        with st.container(border=True):
            st.subheader(f"{customer} · {team}")
            st.write(action)
            st.caption(follow)
            text = f"İlk inceleme için son tarih · {due:%d.%m.%Y %H:%M}"
            if late:
                st.warning("Süre geçti · " + text)
            else:
                st.write(text)
            with st.form(f"close_{task_id}"):
                note = st.text_input("İnceleme sonucu")
                if st.form_submit_button("Görevi tamamla"):
                    if not note.strip():
                        st.warning("Önce inceleme sonucunu yaz.")
                    else:
                        with get_connection() as conn:
                            conn.execute("""
                                UPDATE churnshield_tasks
                                SET completed_at=now(), result_note=%s
                                WHERE id=%s AND completed_at IS NULL
                            """, (note.strip(), task_id))
                        st.rerun()
