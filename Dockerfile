# syntax=docker/dockerfile:1
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    FI_ROOT=/app \
    FI_LOG_FILE=/app/logs/inference.jsonl \
    FI_MODEL_ALIAS=champion

WORKDIR /app

RUN groupadd --system app && useradd --system --gid app --create-home app

# Install the package (dependencies included) from the pinned pyproject.
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir .

# Runtime artifacts: registry, product ranking and the dashboard.
COPY app ./app
COPY scripts ./scripts
COPY results ./results
COPY models ./models
COPY data/gold ./data/gold
COPY data/versions ./data/versions
COPY data/README.md ./data/README.md
COPY .streamlit ./.streamlit

RUN mkdir -p logs reports experiments && chown -R app:app /app

USER app
EXPOSE 8000 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"

CMD ["uvicorn", "football_intelligence.api:app", "--host", "0.0.0.0", "--port", "8000"]
