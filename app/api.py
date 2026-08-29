"""
Minimal FastAPI service for the Bhagavad Gita RAG.

    uvicorn app.api:app --reload --port 8000
    # then: open http://localhost:8000/docs  (interactive)

Endpoints:
    GET  /health            -> readiness + chunk count
    GET  /courses           -> learning-layer course JSON (see app/courses.py)
    POST /ask {question}    -> grounded answer + retrieved sources
    POST /chat/stream       -> multi-turn answer streamed as SSE (see app/chat.py)

The persisted Chroma index, the ONNX embedding model and the in-memory BM25 index
are all loaded during startup (see warm_up), so /health only reports ready once a
question can be answered without a ~10s stall.
"""

import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import courses  # noqa: E402
import embeddings as rag  # noqa: E402
import ratelimit  # noqa: E402
import retrieval  # noqa: E402
from chat import clean_distance, make_router, retrieve_hits  # noqa: E402
from fastapi import FastAPI, HTTPException  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from pydantic import BaseModel  # noqa: E402


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Runs before the server accepts traffic, so a platform health check gates
    # rollout on a warm process instead of a listening socket.
    warm_up()
    yield


app = FastAPI(title="Scripture RAG — Bhagavad Gita", lifespan=lifespan)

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
# Caps the endpoints that spend Gemini quota. Registered after CORS so a 429 still
# carries the CORS headers the browser needs to read it.
app.middleware("http")(ratelimit.middleware)

_collection = None
_ready = False


def get_collection():
    """Load the persisted index once, then reuse.

    Only reads data/raw when the store is EMPTY. It is a prebuilt, read-only artifact
    in a deployment, so parsing 719 JSON files on every boot bought nothing — and
    skipping it means the raw corpus need not ship in the image at all.
    """
    global _collection
    if _collection is None:
        _collection = rag.get_chroma_collection()
        if _collection.count() == 0:
            if rag.IS_PRODUCTION:
                # data/raw is .dockerignore'd, so falling through would fail on a
                # missing directory. Say what actually went wrong instead.
                raise RuntimeError(
                    f"No index at {rag.CHROMA_PERSIST_DIR}. The image must be built with a "
                    "prebuilt Chroma index — run `python src/embeddings.py` before `docker build`."
                )
            rag.index_documents(_collection, rag.load_documents())
    return _collection


def warm_up() -> None:
    """Pay the ~10s cold start at boot rather than charging it to the first question.

    Measured: ~5.9s to load the ONNX embedding model and ~1.7s to tokenise the corpus
    into the in-memory BM25 index. Both are lazy, so without this the first request
    after a deploy or a scale-up blocks for ten seconds.
    """
    global _ready
    collection = get_collection()
    rag.embed_texts(["warm up"])
    retrieval.get_bm25_index(collection)
    _ready = True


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
    return {
        "status": "ok" if _ready else "warming",
        "ready": _ready,
        "chunks": get_collection().count(),
        "embedding": rag.EMBEDDING_MODEL,
    }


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
app.include_router(courses.router)
