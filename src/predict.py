def risk(probability, threshold):
    """
    ChurnShield AI - Merkezi Risk Motoru

    probability: Müşterinin ayrılma olasılığı
    threshold: Modelin karar eşiği
    """

    if not 0 <= probability <= 1 or not 0 < threshold < 1:
        raise ValueError("Geçersiz olasılık veya eşik")

    if probability >= threshold:

        if probability >= 0.75:
            return "Kritik", "Kritik_Risk"

        return "Yüksek", "Yuksek_Risk"

    if probability < 0.30:
        return "Düşük", "Dusuk_Risk"

    return "İzlenmeli", "Izlenmeli"
