from pathlib import Path
import shutil

import pandas as pd

from src.feature_engineering import build_features


ROOT = Path(__file__).resolve().parents[1]

RAW_PATH = ROOT / "data" / "raw" / "customers.csv"

PROCESSED_PATH = (
    ROOT / "data" / "processed" / "customers_features.csv"
)

BACKUP_PATH = ROOT / "data" / "raw" / "customers_backup.csv"


def fix_dataset():

    print("Veri seti kontrol ediliyor...")

    df = pd.read_csv(RAW_PATH)

    print(f"Toplam müşteri sayısı: {len(df)}")

    invalid_rows = df["spend_last_12m"] > df["total_spent"]

    invalid_count = int(invalid_rows.sum())

    print(f"Hatalı kayıt sayısı: {invalid_count}")

    if invalid_count == 0:
        print("Harcama tutarsızlığı bulunamadı.")
        return

    if not BACKUP_PATH.exists():
        shutil.copy2(RAW_PATH, BACKUP_PATH)
        print("Orijinal veri seti yedeklendi.")

    df.loc[invalid_rows, "total_spent"] = df.loc[
        invalid_rows, "spend_last_12m"
    ]

    remaining_errors = (
        df["spend_last_12m"] > df["total_spent"]
    ).sum()

    if remaining_errors != 0:
        raise ValueError("Veri düzeltme işlemi başarısız.")

    features = build_features(df)

    PROCESSED_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_csv(RAW_PATH, index=False)

    features.to_csv(
        PROCESSED_PATH,
        index=False
    )

    print(f"Düzeltilen kayıt sayısı: {invalid_count}")
    print(f"Kalan hatalı kayıt: {remaining_errors}")
    print("İşlenmiş veri seti güncellendi.")
    print("İşlem başarıyla tamamlandı.")


if __name__ == "__main__":
    fix_dataset()