# ChurnShield AI

Hazır giyim müşterilerinin 90 gün boyunca sipariş vermeme riskini inceleyen yerel karar destek paneli. Veriler sentetiktir. Bütçe ve hata etkisi ekranları varsayımlarla çalışır.

## Docker Desktop ile kurulum

Mac veya Windows'ta Docker Desktop açık olmalı. Windows'ta Linux konteynerlerini kullanın. ZIP'i çıkarın ve docker-compose.yml bulunan klasörde terminal veya PowerShell açın. İlk kurulum internet gerektirir. Python, PostgreSQL, pip ve .env dosyası gerekmez.

```sh
docker compose up --build -d
docker compose ps -a
```

PostgreSQL 16 hazır olunca init, boş veritabanında `python -m src.data_loader setup` ile örnek müşterileri yükler. Sonraki açılışlarda mevcut veriyi kontrol eder ve dolu müşteri tablosunu yeniden yüklemez. Görevler ve yayın sınırları için tasks.sql ve release_limits.sql mevcut kayıtlar korunarak uygulanır. Init için Exited (0) başarıdır. API bundan sonra, panel de API hazır olunca başlar. db, api ve dashboard için healthy durumunu bekleyin.

- [Panel](http://localhost:8501)
- [API belgeleri](http://localhost:8000/docs)
- [API durumu](http://localhost:8000/health) ilk kurulumda PostgreSQL ve 10000 müşteri göstermeli.

```sh
docker compose logs -f
docker compose down
docker compose up -d
```

Log takibinden Ctrl+C ile çıkılır. Aynı Compose proje adını (varsayılan olarak klasör adını) koruyun. `churn_pgdata` adlı volume kapatınca kalır. **docker compose down -v verileri siler.** Kod veya model güncellendiğinde ilk komutu yeniden çalıştırın. CSV değiştirmek mevcut kayıtları yenilemez.

### Ayarlar ve kontrol

Yerel demo için varsayılan kullanıcı, parola ve veritabanı adı churn. İsterseniz ilk çalıştırmadan önce .env.example dosyasını .env olarak kopyalayıp düzenleyin. Mevcut volume ilk açılıştaki erişim bilgilerini kullanır. .env dosyanızı paylaşmayın. Docker, bilgisayardaki PostgreSQL'den bağımsızdır ve veritabanı portunu dışarı açmaz. Servisler db:5432 ve http://api:8000 üzerinden haberleşir.

8000 veya 8501 doluysa eski servisleri kapatın veya .env içine ayrı satırlarda `CHURN_API_PORT=18000` ve `CHURN_DASHBOARD_PORT=18501` ekleyin. Ardından Compose'u tekrar başlatıp yeni portları kullanın.

Windows PowerShell ve macOS terminalinde çalışan doğrulama komutları aşağıdadır. Son komut testleri API konteynerinde salt okunur veritabanı bağlantısıyla çalıştırır.

```sh
docker compose ps -a
docker compose logs init
docker compose exec -T -e CHURN_RELEASE_CHECK=1 -e "PGOPTIONS=-c default_transaction_read_only=on" api python -m pytest -q -p no:cacheprovider test
```

## Yerel kurulum (Docker kullanmayanlar için)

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
