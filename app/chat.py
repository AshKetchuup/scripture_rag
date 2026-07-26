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
from collections.abc import Iterator, Sequence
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


def retrieve_hits(
    collection,
    query: str,
    top_k: int,
    history: Sequence[Message],
    commentator_count: int | None = None,
) -> list[dict]:
    """Hybrid retrieval for one turn, with conversation history folded in.

    Mirrors the REPL: `conversational_query` decides whether history belongs in the
    embedded text, and `filter_context` supplies only prior USER turns for verse
    filter inheritance.
    """
    pool_size = max(top_k, commentator_count * 8, 20) if commentator_count else top_k
    turns = [{"role": message.role, "content": message.content} for message in history]

    # method="hybrid" explicitly, matching scripts/parajnana.py: a stray
    # RETRIEVAL_METHOD in the deployment environment must not be able to downgrade
    # the served retriever to dense, or select the still-stubbed graph backend.
    retrieval_query = retrieval.conversational_query(turns, query)
    hits = retrieval.retrieve(
        collection,
        retrieval_query,
        pool_size,
        method="hybrid",
        question=query,
        context=retrieval.filter_context(turns),
    )
    return select_commentator_views(hits, commentator_count) if commentator_count else hits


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


def generate_tokens(messages: Sequence[Message], hits: list[dict]) -> Iterator[str]:
    """Yield answer chunks, streaming natively when the pipeline supports it."""
    question = messages[-1].content
    turns = [{"role": message.role, "content": message.content} for message in messages]

    if hasattr(rag, "generate_chat_answer_stream"):
        yield from rag.generate_chat_answer_stream(turns[:-1], question, hits)
        return

    yield from _stream_grounded_answer(question, hits)


def _stream_grounded_answer(question: str, hits: list[dict]) -> Iterator[str]:
    """Single-turn streaming fallback built on the same prompt as `generate_answer`."""
    context = "\n\n".join(
        f"[{hit['meta'].get('_id')} · {hit['meta'].get('commentator')}]\n{hit['text']}" for hit in hits
    )
    user_prompt = f"Context:\n{context}\n\nQuestion: {question}\n\nAnswer with citations:"

    if rag.CHAT_PROVIDER == "gemini":
        from google.genai import types

        stream = rag.gemini_client().models.generate_content_stream(
            model=rag.CHAT_MODEL,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=rag.GROUNDED_ANSWER_SYSTEM_PROMPT, temperature=0.2
            ),
        )
        for chunk in stream:
            if chunk.text:
                yield chunk.text
        return

    stream = rag.openai_client().chat.completions.create(
        model=rag.CHAT_MODEL,
        temperature=0.2,
        stream=True,
        messages=[
            {"role": "system", "content": rag.GROUNDED_ANSWER_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    )
    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta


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
