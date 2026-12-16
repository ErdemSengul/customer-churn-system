import pandas as pd


def _base_action(customer, risk_level):
    complaints = customer["complaint_count"]
    tickets = customer["support_tickets"]
    previous_orders = customer["orders_prev_3m"]
    recent_orders = customer["orders_last_3m"]

    has_support_history = (
        (pd.notna(complaints) and complaints > 0)
        or (pd.notna(tickets) and tickets > 0)
    )
    orders_declined = (
        pd.notna(previous_orders)
        and pd.notna(recent_orders)
        and recent_orders < previous_orders
    )
    high_risk = risk_level in {"Yüksek", "Kritik"}

    if high_risk and has_support_history:
        return {
            "action": "Destek geçmişini incele",
            "reason": (
                f"Risk seviyesi {risk_level.lower()} ve müşterinin "
                "şikâyet veya destek kaydı var."
            ),
        }

    if high_risk and orders_declined:
        return {
            "action": "Geri kazanma kampanyasına aday olarak işaretle",
            "reason": (
                f"Risk seviyesi {risk_level.lower()}. Son üç ayda sipariş "
                f"sayısı önceki üç aya göre {int(previous_orders)} adetten "
                f"{int(recent_orders)} adede düştü."
            ),
        }

    if high_risk:
        return {
            "action": "Müşteri profilini öncelikli incele",
            "reason": f"Model müşterinin risk seviyesini {risk_level.lower()} olarak belirledi.",
        }

    if orders_declined:
        return {
            "action": "Sipariş eğilimini takip et",
            "reason": (
                f"Son üç ayda {int(recent_orders)} sipariş var. "
                f"Önceki üç ayda {int(previous_orders)} sipariş vardı."
            ),
        }

    if risk_level == "İzlenmeli":
        return {
            "action": "Müşteriyi takip listesine al",
            "reason": "Modelin risk değerlendirmesi izlenmeli seviyesinde.",
        }

    return {
        "action": "Mevcut sadakat programına devam et",
        "reason": "Model düşük risk gösteriyor.",
    }

def recommend_action(customer, risk_level):
    result = _base_action(customer, risk_level)
    deadline = {
        "Kritik": "4 saat",
        "Yüksek": "24 saat",
        "İzlenmeli": "3 gün",
        "Düşük": "30 gün",
    }[risk_level]

    def positive(key):
        value = customer.get(key)
        return pd.notna(value) and value > 0

    prev = customer.get("orders_prev_3m")
    last = customer.get("orders_last_3m")
    decline = pd.notna(prev) and pd.notna(last) and last < prev

    if risk_level in ("Kritik", "Yüksek") and (
        positive("complaint_count") or positive("support_tickets")
    ):
        team = "Müşteri desteği"
        step = "Son destek kaydını incele. Açık sorun varsa çözüm sorumlusunu belirle."
    elif decline:
        team = "Müşteri ilişkileri"
        step = "Sipariş düşüşünün nedenini incele ve sonraki dönemde sipariş sayısını karşılaştır."
    elif risk_level in ("Kritik", "Yüksek"):
        team = "Müşteri ilişkileri"
        step = "Son alışverişi ve ürün kullanımını incele. Risk nedenini doğrulamadan teklif verme."
    else:
        team = "Müşteri analitiği"
        step = "Bir sonraki ölçümde riskin ve sipariş sayısının değişimini kontrol et."

    return {**result, "team": team, "review_within": deadline, "follow_up": step}
