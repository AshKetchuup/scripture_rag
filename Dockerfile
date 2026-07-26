FROM python:3.11-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    MODEL_CACHE_DIR=/opt/models

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install -r requirements.txt

ARG EMBEDDING_MODEL=BAAI/bge-base-en-v1.5
ENV EMBEDDING_MODEL=${EMBEDDING_MODEL}
COPY scripts/prefetch_model.py /tmp/prefetch_model.py
RUN python /tmp/prefetch_model.py

WORKDIR /build
COPY src/ ./src/
COPY scripts/build_index.py ./scripts/build_index.py
COPY data/raw/ ./data/raw/
RUN python scripts/build_index.py

FROM python:3.11-slim AS runtime

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONIOENCODING=utf-8 \
    MODEL_CACHE_DIR=/opt/models \
    APP_ENV=production \
    LLM_PROVIDER=gemini \
    LLM_MODEL=gemini-flash-lite-latest

COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /opt/models /opt/models
RUN chmod -R a+rX /opt/models

WORKDIR /app
COPY src/ ./src/
COPY app/ ./app/
COPY --from=builder /build/data/processed/chroma/ ./data/processed/chroma/

RUN useradd --create-home --uid 10001 appuser && chown -R appuser:appuser /app
USER appuser

ENV PORT=8080
EXPOSE 8080

CMD ["sh", "-c", "exec uvicorn app.api:app --host 0.0.0.0 --port ${PORT} --workers 1"]
