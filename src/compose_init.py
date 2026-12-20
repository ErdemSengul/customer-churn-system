"""One-shot Compose bootstrap. Never reset or replace an existing dataset."""
import subprocess
import sys

from src.config import SQL_DIR, RAW_CSV
from src.data_loader import TABLES, get_connection


def main():
    with get_connection() as conn:
        conn.autocommit = True
        # Serialize parallel starts across the setup subprocess and both SQL files.
        conn.execute("SELECT pg_advisory_lock(74163210)")
        required = [*TABLES, "churn_dataset"]
        complete = all(conn.execute("SELECT to_regclass(%s)", (table,)).fetchone()[0]
                       for table in required)
        if not complete or not conn.execute("SELECT EXISTS (SELECT FROM customers)").fetchone()[0]:
            if not RAW_CSV.is_file():
                raise FileNotFoundError(RAW_CSV)
            subprocess.run([sys.executable, "-m", "src.data_loader", "setup"], check=True)
        else:
            print("Müşteriler mevcut. Şema kurulumu ve CSV aktarımı atlandı.")
            subprocess.run([sys.executable, "-m", "src.data_loader", "check"], check=True)

        with conn.transaction():
            for name in ("tasks.sql", "release_limits.sql"):
                conn.execute((SQL_DIR / name).read_text(encoding="utf-8"))
            if not conn.execute("SELECT EXISTS (SELECT FROM churn_dataset)").fetchone()[0]:
                raise RuntimeError("Müşteri görünümü boş.")
    print("Veritabanı hazır.")


if __name__ == "__main__":
    main()
