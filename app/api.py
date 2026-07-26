"""
Minimal FastAPI service for the Bhagavad Gita RAG.

    uvicorn app.api:app --reload --port 8000
    # then: open http://localhost:8000/docs  (interactive)

Endpoints:
    GET  /health        -> readiness + chunk count
    POST /ask {question} -> grounded answer + retrieved sources

The Chroma index is built lazily on the first request (instant afterwards,
since it's persisted to disk).
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import embeddings as rag  # noqa: E402
import retrieval  # noqa: E402
from fastapi import FastAPI, HTTPException  # noqa: E402
from pydantic import BaseModel  # noqa: E402

app = FastAPI(title="Scripture RAG — Bhagavad Gita")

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
    hits = retrieval.retrieve(get_collection(), request.question, request.top_k)
    try:
        rag.require_generation_key()
        answer = rag.generate_answer(request.question, hits)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Generation failed: {exc}") from exc

    sources = [
        Source(
            id=hit["meta"].get("_id"),
            commentator=hit["meta"].get("commentator"),
            distance=None if math.isnan(hit["distance"]) else hit["distance"],
        )
        for hit in hits
    ]
    return AskResponse(answer=answer, sources=sources)
