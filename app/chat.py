"""
Streaming chat endpoint for the Gita RAG (Server-Sent Events).

    POST /chat/stream  {messages: [{role, content}, ...], top_k}

The response is an SSE stream of newline-delimited events:

    event: sources   data: [{id, chapter, verse, commentator, distance, text}, ...]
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
from collections.abc import Sequence
from typing import Any, Literal

import embeddings as rag
import retrieval
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

router = APIRouter(prefix="/chat", tags=["chat"])


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    messages: list[Message] = Field(min_length=1)
    top_k: int = rag.RETRIEVAL_TOP_K


def as_turns(messages: Sequence[Message]) -> list[dict]:
    return [{"role": message.role, "content": message.content} for message in messages]


def retrieve_hits(collection, query: str, top_k: int, history: Sequence[Message]) -> list[dict]:
    """Retrieve for this turn, folding in earlier turns so vague follow-ups still land.

    `question=` is passed separately from the embedded query: hard metadata filters must
    come from THIS turn, while the condensed text is what gets embedded.
    """
    turns = as_turns(history)
    return retrieval.retrieve(
        collection,
        retrieval.conversational_query(turns, query),
        top_k,
        question=query,
        context=retrieval.filter_context(turns),
    )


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
        }
        for hit in hits
    ]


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
                    hits = retrieve_hits(get_collection(), question, request.top_k, request.messages[:-1])
                    queue.put_nowait(sse("sources", serialise_sources(hits)))
                    rag.require_generation_key()
                    history = as_turns(request.messages[:-1])
                    for token in rag.generate_chat_answer_stream(history, question, hits):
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
