FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_SERVER_FILE_WATCHER_TYPE=none

WORKDIR /app
COPY requirements-panel.txt ./
RUN python -m pip install --no-cache-dir --only-binary=:all: -r requirements-panel.txt \
    && useradd --create-home --uid 10001 churnshield

COPY src/ ./src/
COPY sql/ ./sql/
COPY models/ ./models/
COPY data/ ./data/
COPY .streamlit/config.toml ./.streamlit/config.toml
COPY test/ ./test/

USER churnshield
# Fail the build if the checked-in model or its input schema is unusable.
RUN python -c "import pandas as pd; from src.config import RAW_CSV; from src.predict import predict_dataframe; predict_dataframe(pd.read_csv(RAW_CSV, nrows=1))"
