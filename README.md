# ChurnShield AI

Hazır giyim müşterilerinin 90 gün boyunca sipariş vermeme riskini inceleyen yerel karar destek paneli. Veriler sentetiktir. Bütçe ve hata etkisi ekranları varsayımlarla çalışır.

## Yerel kurulum

Python 3.12 ve PostgreSQL 16 ile test edildi. Proje kökünde aşağıdaki komutları çalıştırın.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-panel.txt
cp -n .env.example .env
```

Yerel PostgreSQL üzerinde boş bir geliştirme veritabanı oluşturun. Bağlantı bilgilerini .env dosyasına girin. Şema oluşturma yetkisi gerekir. Aşağıdaki komutlar şemayı, örnek müşterileri ve panel tablolarını hazırlar.

```bash
python -m src.data_loader setup
python - <<'PY'
from pathlib import Path
from src.data_loader import get_connection
with get_connection() as conn:
    for sql in ("sql/tasks.sql", "sql/release_limits.sql"):
        conn.execute(Path(sql).read_text())
PY
python -m uvicorn src.api:app --reload
```

İkinci terminalde proje kökünden paneli başlatın.

```bash
.venv/bin/python -m streamlit run src/dashboard.py
```

[Paneli aç](http://localhost:8501). Testler için proje kökünde `bash release_check.sh` çalıştırın. Bazı testler depodaki örnek veri ve kayıtlı modele bağlıdır. Panel bağımlılıkları kayıtlı modeli çalıştırmak içindir. Yeniden eğitim için ayrıca MLflow ve XGBoost gerekir.
