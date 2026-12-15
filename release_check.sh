#!/bin/bash
set -eu
cd "$(dirname "$0")"
export CHURN_RELEASE_CHECK=1
export PGOPTIONS="${PGOPTIONS:-} -c default_transaction_read_only=on"
if .venv/bin/python -B -m pytest -p no:cacheprovider -q test; then
    echo "GEÇTİ — Uygulama ve salt okunur veritabanı kontrolleri başarılı."
else
    echo "DUR — Başarısız testleri incele."
    exit 1
fi
