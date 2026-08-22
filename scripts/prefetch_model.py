"""Download the local embedding model at IMAGE BUILD time, not at boot.

    MODEL_CACHE_DIR=/opt/models python scripts/prefetch_model.py

fastembed fetches ~209 MB of ONNX weights the first time it embeds anything. Left to
runtime that lands on the first request after every cold start, and makes the service
depend on HuggingFace being reachable. Running this in the Dockerfile bakes the
weights into a layer instead.

Imports nothing from src/ on purpose: it needs no Chroma index, no .env and no API
key, so it can run in a build stage that has only requirements.txt installed.
"""

import os
import sys

MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-base-en-v1.5")
CACHE = os.getenv("MODEL_CACHE_DIR") or None

WARMUP_TEXT = "warm up"


def main() -> int:
    """Fetch the weights and prove it by embedding once.

    The embed call is the whole point of the script, not a smoke test: constructing
    TextEmbedding may defer the download, and a build that only *looks* like it cached
    the model is worse than no prefetch at all.
    """
    from fastembed import TextEmbedding

    print(f"[prefetch] {MODEL} -> {CACHE or 'fastembed default cache'}", flush=True)
    embedder = TextEmbedding(model_name=MODEL, cache_dir=CACHE)

    vector = next(iter(embedder.embed([WARMUP_TEXT])))
    print(f"[prefetch] ok — {len(vector)} dims", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
