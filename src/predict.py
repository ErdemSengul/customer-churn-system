
"""
Eğitilmiş En İyi Churn Modeli ile Toplu ve Tekil Müşteri Tahmini (Inference).

Komut satırından kullanım:
    python -m src.predict
    python -m src.predict --source csv --input data/raw/customers.csv
    python -m src.predict --output data/processed/churn_predictions.csv --top 10

Python / Dashboard içinden kullanım:
    from src.predict import predict_dataframe, predict_single
    preds_df = predict_dataframe(df_customers)
    single_res = predict_single(customer_dict)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from src.config import BEST_MODEL_PATH, RAW_CSV, ROOT
from src.pipeline import get_feature_columns

DEFAULT_PREDICTIONS_CSV = RAW_CSV.parent.parent / "processed" / "churn_predictions.csv"

CONTEXT_COLS = [
    "recency_days",
    "orders_last_12m",
    "total_spent",
    "csat",
    "preferred_product",
    "top_season_product",
    "loyalty_score",
]


def load_model_bundle(model_path: Path = BEST_MODEL_PATH) -> dict[str, Any]:
    """Eğitilmiş model paketini (pipeline, threshold, feature listesi) yükler."""
    model_path = Path(model_path)
    if not model_path.is_file():
        raise FileNotFoundError(
            f"Eğitilmiş model bulunamadı: {model_path}\n"
            "Önce modeli eğitin: python -m src.train"
        )
    bundle = joblib.load(model_path)
    required_keys = {"pipeline", "threshold"}
    if not isinstance(bundle, dict) or not required_keys.issubset(bundle.keys()):
        raise ValueError(
            f"Geçersiz model paketi formatı ({model_path}). "
            "Beklenen anahtarlar: 'pipeline', 'threshold'."
        )
    return bundle


def load_prediction_dataframe(
    source: str = "auto",
    input_csv: Path | None = None,
) -> tuple[pd.DataFrame, str]:
    """
    Tahmin yapılacak veriyi yükler.
    source:
      - 'auto': Önce PostgreSQL (churn_dataset), bağlantı yoksa RAW_CSV
      - 'db'  : Yalnızca PostgreSQL
      - 'csv' : input_csv veya varsayılan RAW_CSV
    """
    if source == "csv":
        csv_path = Path(input_csv) if input_csv else RAW_CSV
        if not csv_path.is_file():
            raise FileNotFoundError(f"CSV dosyası bulunamadı: {csv_path}")
        return pd.read_csv(csv_path), f"CSV ({csv_path})"

    if source == "db":
        from src.data_loader import load_customers

        return load_customers(), "PostgreSQL (churn_dataset)"

    # source == "auto"
    if input_csv is not None:
        csv_path = Path(input_csv)
        if not csv_path.is_file():
            raise FileNotFoundError(f"CSV dosyası bulunamadı: {csv_path}")
        return pd.read_csv(csv_path), f"CSV ({csv_path})"

    try:
        from src.data_loader import load_customers

        return load_customers(), "PostgreSQL (churn_dataset)"
    except Exception as exc:
        if not RAW_CSV.is_file():
            raise FileNotFoundError(
                f"PostgreSQL bağlantısı kurulamadı ({exc}) ve {RAW_CSV} bulunamadı. "
                "Önce 'python -m src.data_loader generate' çalıştırın."
            ) from exc
        return pd.read_csv(RAW_CSV), f"CSV ({RAW_CSV.name})"


def _prepare_features(df: pd.DataFrame, bundle: dict[str, Any]) -> pd.DataFrame:
    """Hedef/sızıntı kolonlarını ayıklar ve eğitimdeki özellik sırasını garanti eder."""
    expected_cols: list[str] | None = bundle.get("raw_feature_cols")
    if expected_cols:
        missing = [c for c in expected_cols if c not in df.columns]
        if missing:
            raise ValueError(
                "Tahmin verisinde modelin beklediği sütunlar eksik: "
                + ", ".join(missing)
            )
        return df[expected_cols].copy()

    num_cols, cat_cols = get_feature_columns(df)
    return df[num_cols + cat_cols].copy()


def assign_risk_tiers(probs: np.ndarray, threshold: float) -> np.ndarray:
    """
    Optimal karar eşiğine göre dinamik ve hatasız risk segmentasyonu üretir.
    threshold < 0.30 veya > 0.75 durumlarında da sınır çakışması yaratmaz.
    """
    watch_cutoff = round(threshold * 0.55, 4)
    critical_cutoff = round(max(0.75, threshold + (1.0 - threshold) * 0.50), 4)

    conditions = [
        probs >= critical_cutoff,
        probs >= threshold,
        probs >= watch_cutoff,
    ]
    choices = ["Kritik_Risk", "Yuksek_Risk", "Izlenmeli"]
    return np.select(conditions, choices, default="Dusuk_Risk")


def predict_dataframe(
    df_customers: pd.DataFrame,
    model_path: Path = BEST_MODEL_PATH,
    threshold_override: float | None = None,
    include_context: bool = False,
) -> pd.DataFrame:
    """
    Müşteri DataFrame'i için churn olasılığı, ikili tahmin ve risk sınıfı üretir.

    Parametreler:
        df_customers       : Ham veya veritabanından okunan müşteri tablosu
        model_path         : Kayıtlı .joblib model yolu
        threshold_override : İsteğe bağlı özel karar eşiği (None ise eğitimdeki optimal eşik kullanılır)
        include_context    : True ise özet müşteri metriklerini de çıktı tablosuna ekler
    """
    if df_customers.empty:
        raise ValueError("Tahmin yapılacak veri seti boş.")

    bundle = load_model_bundle(model_path)
    pipeline = bundle["pipeline"]
    threshold = float(threshold_override) if threshold_override is not None else float(bundle["threshold"])
    model_name = bundle.get("model_name", "Unknown_Model")

    X = _prepare_features(df_customers, bundle)
    probs = pipeline.predict_proba(X)[:, 1]
    preds = (probs >= threshold).astype(int)
    risk_tiers = assign_risk_tiers(probs, threshold)

    if "customer_id" in df_customers.columns:
        customer_ids = df_customers["customer_id"].values
    else:
        customer_ids = [f"CUST_{i:05d}" for i in range(1, len(df_customers) + 1)]

    result = pd.DataFrame({
        "customer_id": customer_ids,
        "churn_probability": np.round(probs, 4),
        "churn_prediction": preds,
        "risk_tier": risk_tiers,
        "applied_threshold": round(threshold, 4),
        "model_name": model_name,
    })

    if include_context:
        for col in CONTEXT_COLS:
            if col in df_customers.columns:
                result[col] = df_customers[col].values

    return result


def predict_single(
    customer_data: dict[str, Any] | pd.Series,
    model_path: Path = BEST_MODEL_PATH,
    threshold_override: float | None = None,
) -> dict[str, Any]:
    """Tek bir müşteri kaydı (dict/Series) için anlık churn tahmini döndürür."""
    row_df = pd.DataFrame([dict(customer_data)])
    pred_df = predict_dataframe(
        row_df,
        model_path=model_path,
        threshold_override=threshold_override,
        include_context=False,
    )
    return pred_df.iloc[0].to_dict()


def run_batch_prediction(
    source: str = "auto",
    input_csv: Path | None = None,
    output_csv: Path = DEFAULT_PREDICTIONS_CSV,
    model_path: Path = BEST_MODEL_PATH,
    threshold_override: float | None = None,
    top_n: int = 10,
) -> pd.DataFrame:
    """Uçtan uca toplu tahmin çalıştırır, CSV olarak kaydeder ve özeti yazdırır."""
    print("[1/3] Model ve veri yükleniyor...")
    bundle = load_model_bundle(model_path)
    df_raw, source_name = load_prediction_dataframe(source=source, input_csv=input_csv)
    used_threshold = float(threshold_override) if threshold_override is not None else float(bundle["threshold"])

    print(
        f"      Kaynak: {source_name} | Müşteri sayısı: {len(df_raw)} | "
        f"Model: {bundle.get('model_name')} | Eşik: {used_threshold:.4f}"
    )

    print("[2/3] Churn olasılıkları hesaplanıyor...")
    preds_df = predict_dataframe(
        df_raw,
        model_path=model_path,
        threshold_override=threshold_override,
        include_context=True,
    )

    output_csv = Path(output_csv)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    preds_df.to_csv(output_csv, index=False)

    churn_count = int(preds_df["churn_prediction"].sum())
    churn_rate = preds_df["churn_prediction"].mean() * 100
    tier_dist = preds_df["risk_tier"].value_counts().to_dict()

    print(f"[3/3] Tahminler kaydedildi: {output_csv}")
    print(f"\n=== TAHMİN ÖZETİ ===")
    print(f"Tahmin Edilen Churn : {churn_count} / {len(preds_df)} (%{churn_rate:.2f})")
    print(f"Risk Dağılımı       : {tier_dist}")

    if top_n > 0:
        print(f"\n=== EN YÜKSEK RİSKLİ İLK {min(top_n, len(preds_df))} MÜŞTERİ ===")
        top_df = preds_df.sort_values(by="churn_probability", ascending=False).head(top_n)
        display_cols = [
            c for c in ["customer_id", "churn_probability", "churn_prediction", "risk_tier", "recency_days", "total_spent", "csat"]
            if c in top_df.columns
        ]
        print(top_df[display_cols].to_string(index=False))

    return preds_df


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m src.predict",
        description="Eğitilmiş churn modeli ile müşteri tahminleri üretir.",
    )
    parser.add_argument(
        "--source",
        choices=["auto", "db", "csv"],
        default="auto",
        help="Veri kaynağı: auto (önce DB, yoksa CSV), db veya csv (varsayılan: auto)",
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=None,
        help="Özel girdi CSV dosya yolu (örn. yeni müşteri listesi)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_PREDICTIONS_CSV,
        help=f"Çıktı CSV yolu (varsayılan: {DEFAULT_PREDICTIONS_CSV.relative_to(ROOT)})",
    )
    parser.add_argument(
        "--model",
        type=Path,
        default=BEST_MODEL_PATH,
        help=f"Model dosya yolu (varsayılan: {BEST_MODEL_PATH.relative_to(ROOT)})",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=None,
        help="İsteğe bağlı özel olasılık eşiği (0-1 arası)",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=10,
        help="Terminale yazdırılacak en riskli müşteri sayısı (varsayılan: 10)",
    )
    args = parser.parse_args(argv)

    try:
        run_batch_prediction(
            source=args.source,
            input_csv=args.input,
            output_csv=args.output,
            model_path=args.model,
            threshold_override=args.threshold,
            top_n=args.top,
        )
        return 0
    except Exception as exc:
        print(f"HATA: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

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

