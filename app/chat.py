"""
Streaming chat endpoint for the Gita RAG (Server-Sent Events).

    POST /chat/stream  {messages: [{role, content}, ...], top_k}

The response is an SSE stream of newline-delimited events:

    event: sources   data: [{id, chapter, verse, commentator, distance, text, via}, ...]
    event: token     data: {"text": "..."}
    event: error     data: {"message": "..."}
    event: done      data: {}

`sources` always arrives first so the UI can render citations while the answer
is still being generated.

This is the web equivalent of `scripts/parajnana.py`: same conversational
retrieval and same multi-turn streaming generator, driven by a request body
instead of a terminal loop.
"""

import asyncio
import json
import math
import os
from collections.abc import Iterator, Sequence
from typing import Any, Literal

import embeddings as rag
import graph_retrieval
import retrieval
from dashes import strip_dashes_stream
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

router = APIRouter(prefix="/chat", tags=["chat"])

# The served retriever: hybrid plus the graph leg. GRAPH_RETRIEVAL=0 switches the graph
# off without a redeploy of the code.
SERVED_METHOD = "hybrid" if os.getenv("GRAPH_RETRIEVAL", "1") == "0" else "graph"
LINKED_VERSES = 6  # sources for "what is 18.66 linked to?": the verse and five others


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    messages: list[Message] = Field(min_length=1)
    top_k: int = rag.RETRIEVAL_TOP_K
    commentator_count: int = Field(default=3, ge=1, le=5)


def select_commentator_views(hits: list[dict], commentator_count: int) -> list[dict]:
    selected: list[dict] = []
    seen: set[str] = set()
    for hit in hits:
        commentator = str(hit["meta"].get("commentator", ""))
        if commentator in seen:
            continue
        selected.append(hit)
        seen.add(commentator)
        if len(selected) >= commentator_count:
            break
    return selected


def select_linked_verses(hits: list[dict], limit: int = LINKED_VERSES) -> list[dict]:
    """One hit per verse. For a question about links the verses are the answer, so the
    one-hit-per-commentator rule above would throw most of it away."""
    by_verse: dict[str, dict] = {}
    for hit in hits:
        by_verse.setdefault(hit["meta"]["_id"], hit)
    return list(by_verse.values())[:limit]


def retrieve_hits(
    collection,
    query: str,
    top_k: int,
    history: Sequence[Message],
    commentator_count: int | None = None,
) -> list[dict]:
    """Hybrid + graph retrieval for one turn, with conversation history folded in.

    Mirrors the REPL: `conversational_query` decides whether history belongs in the
    embedded text, and `filter_context` supplies only prior USER turns for verse
    filter inheritance.
    """
    pool_size = max(top_k, commentator_count * 8, 20) if commentator_count else top_k
    turns = [{"role": message.role, "content": message.content} for message in history]

    # The method is explicit: a stray RETRIEVAL_METHOD in the deployment environment must
    # not be able to downgrade the served retriever to dense.
    retrieval_query = retrieval.conversational_query(turns, query)
    hits = retrieval.retrieve(
        collection,
        retrieval_query,
        pool_size,
        method=SERVED_METHOD,
        question=query,
        context=retrieval.filter_context(turns),
    )
    if not commentator_count:
        return hits
    if hits and SERVED_METHOD == "graph" and graph_retrieval.is_link_question(query, hits[0]["filters"]):
        return select_linked_verses(hits)
    return select_commentator_views(hits, commentator_count)


def clean_distance(value: Any) -> float | None:
    """NaN marks a hit only BM25 surfaced; NaN is not valid JSON."""
    if value is None:
        return None
    distance = float(value)
    return None if math.isnan(distance) else distance


def serialise_sources(hits: list[dict]) -> list[dict]:
    return [
        {
            "id": hit["meta"].get("_id"),
            "chapter": hit["meta"].get("chapter"),
            "verse": hit["meta"].get("verse"),
            "commentator": hit["meta"].get("commentator"),
            "distance": clean_distance(hit.get("distance")),
            "text": hit["text"],
            # Why the graph leg brought it: a topic, or a cross-reference. None otherwise.
            "via": hit.get("via"),
        }
        for hit in hits
    ]


def generate_tokens(messages: Sequence[Message], hits: list[dict]) -> Iterator[str]:
    """Yield answer chunks as Gemini streams them, with prior turns as context."""
    turns = [{"role": message.role, "content": message.content} for message in messages]
    yield from rag.generate_chat_answer_stream(turns[:-1], messages[-1].content, hits)


def sse(event: str, data: Any) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def make_router(get_collection) -> APIRouter:
    """Bind the endpoint to the app's lazily-built Chroma collection."""

    @router.post("/stream")
    async def chat_stream(request: ChatRequest):
        async def events():
            queue: asyncio.Queue[str | None] = asyncio.Queue()

            def produce() -> None:
                try:
                    question = request.messages[-1].content
                    hits = retrieve_hits(
                        get_collection(),
                        question,
                        request.top_k,
                        request.messages[:-1],
                        request.commentator_count,
                    )
                    queue.put_nowait(sse("sources", serialise_sources(hits)))
                    rag.require_generation_key()
                    for token in generate_tokens(request.messages, hits):
                        queue.put_nowait(sse("token", {"text": token}))
                except Exception as exc:  # surfaced to the UI instead of a dead stream
                    queue.put_nowait(sse("error", {"message": f"{type(exc).__name__}: {exc}"}))
                finally:
                    queue.put_nowait(sse("done", {}))
                    queue.put_nowait(None)

            task = asyncio.create_task(asyncio.to_thread(produce))
            try:
                while True:
                    chunk = await queue.get()
                    if chunk is None:
                        break
                    yield chunk
            finally:
                await task

        return StreamingResponse(
            events(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    return router
