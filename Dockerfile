# Backend image for the Gita RAG API (FastAPI + Chroma + fastembed).
# The Next.js app in web/ deploys separately and proxies to this over BACKEND_URL.
#
#   docker build -t scripture-rag-api .
#   docker run --rm -p 8080:8080 -e GEMINI_API_KEY=... scripture-rag-api
#
# Two things are baked in so a cold start never reaches the network:
#   * the ONNX embedding weights (~209 MB) — see scripts/prefetch_model.py
#   * the prebuilt Chroma index (~49 MB) — read-only at runtime
# Build the index BEFORE building the image (python src/embeddings.py); it is a
# build artifact keyed by (corpus, embedding model), not something to rebuild here.

# ---------------------------------------------------------------------------
# Stage 1 — dependencies + model weights
# ---------------------------------------------------------------------------
FROM python:3.11-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copied alone so the dependency layer caches independently of application code.
COPY requirements.txt .
RUN pip install -r requirements.txt

# Bake the weights into their own layer, keyed by the model name.
ENV MODEL_CACHE_DIR=/opt/models
ARG EMBEDDING_MODEL=BAAI/bge-base-en-v1.5
ENV EMBEDDING_MODEL=${EMBEDDING_MODEL}
COPY scripts/prefetch_model.py /tmp/prefetch_model.py
RUN python /tmp/prefetch_model.py

# ---------------------------------------------------------------------------
# Stage 2 — runtime
# ---------------------------------------------------------------------------
FROM python:3.11-slim AS runtime

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONIOENCODING=utf-8 \
    MODEL_CACHE_DIR=/opt/models \
    # Real env vars beat any stray .env — see load_dotenv in src/embeddings.py.
    APP_ENV=production

COPY --from=builder /opt/venv /opt/venv
# huggingface_hub writes its tree-cache files 0600, so the non-root runtime user below
# cannot read them and logs a "corrupted tree cache" warning on every boot.
COPY --from=builder /opt/models /opt/models
RUN chmod -R a+rX /opt/models

WORKDIR /app
# Explicit COPYs, not `COPY . .`: the image gets code and the built index, nothing else.
# REPO_ROOT in embeddings.py resolves to /app, so the index must sit at this path.
COPY src/ ./src/
COPY app/ ./app/
COPY data/processed/chroma/ ./data/processed/chroma/

# Non-root, and the app never writes to disk at runtime (the index is read-only).
RUN useradd --create-home --uid 10001 appuser && chown -R appuser:appuser /app
USER appuser

# Cloud Run and friends inject PORT; 8080 is the convention when they don't.
ENV PORT=8080
EXPOSE 8080

# One worker per container ON PURPOSE: the BM25 index is per-process and in memory,
# so N workers cost N x the RAM and N x the ~1.7s build for no throughput gain.
# Scale with container replicas instead.
CMD ["sh", "-c", "exec uvicorn app.api:app --host 0.0.0.0 --port ${PORT} --workers 1"]
