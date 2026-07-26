"""
Minimal FastAPI service for the Bhagavad Gita RAG.

    uvicorn app.api:app --reload --port 8000
    # then: open http://localhost:8000/docs  (interactive)

Endpoints:
    GET  /health            -> readiness + chunk count
    POST /ask {question}    -> grounded answer + retrieved sources
    POST /chat/stream       -> multi-turn answer streamed as SSE (see app/chat.py)

The Chroma index is built lazily on the first request (instant afterwards,
since it's persisted to disk).
"""

import os
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import embeddings as rag  # noqa: E402
from chat import clean_distance, make_router, retrieve_hits  # noqa: E402
import retrieval  # noqa: E402
from fastapi import FastAPI, HTTPException  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from pydantic import BaseModel  # noqa: E402

app = FastAPI(title="Scripture RAG — Bhagavad Gita")

# The Next.js dev server runs on a different origin; override with CORS_ORIGINS.
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

_collection = None


def get_collection():
    """Lazily build/load the index once, then reuse."""
    global _collection
    if _collection is None:
        documents = rag.load_documents()
        _collection = rag.get_chroma_collection()
        rag.index_documents(_collection, documents)
    return _collection


class AskRequest(BaseModel):
    question: str
    top_k: int = rag.RETRIEVAL_TOP_K


class Source(BaseModel):
    id: str | None
    commentator: str | None
    # None for a hit only BM25 surfaced (no dense distance); NaN isn't valid JSON.
    distance: float | None


class AskResponse(BaseModel):
    answer: str
    sources: list[Source]


@app.get("/health")
def health():
    return {"status": "ok", "chunks": get_collection().count(), "embedding": rag.EMBEDDING_MODEL}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):
    hits = retrieve_hits(get_collection(), request.question, request.top_k, [])
    try:
        rag.require_generation_key()
        answer = rag.generate_answer(request.question, hits)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Generation failed: {exc}") from exc

    sources = [
        Source(
            id=hit["meta"].get("_id"),
            commentator=hit["meta"].get("commentator"),
            distance=clean_distance(hit.get("distance")),
        )
        for hit in hits
    ]
    return AskResponse(answer=answer, sources=sources)


app.include_router(make_router(get_collection))
