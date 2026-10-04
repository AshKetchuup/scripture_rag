"""
Cross-encoder reranking — stubs. The ranking logic is yours to write (AGENTS.md).

Spec, pitfalls and the measurement protocol: docs/RERANKER.md.

Model loading below is plumbing and is implemented. Everything that decides an
ORDER raises NotImplementedError — that is the part worth understanding.

    RERANK_MODEL   fastembed cross-encoder name (default: Xenova/ms-marco-MiniLM-L-6-v2)
    RERANK_POOL    how many fused candidates get scored (default: 30)
    RERANK_INPUT_CHARS  per-document char cap fed to the encoder (default: 2000)
"""

from __future__ import annotations

import os

RERANK_MODEL = os.getenv("RERANK_MODEL", "BAAI/bge-reranker-base")
RERANK_POOL = int(os.getenv("RERANK_POOL", "30"))

# A cross-encoder truncates at 512 tokens; 2000 chars is roughly that. Measured on this
# corpus: 11.6% of chunks are longer, up to 35,403 chars. Cap here, not in the index —
# the model sees a window, the generator still gets the full passage.
RERANK_INPUT_CHARS = int(os.getenv("RERANK_INPUT_CHARS", "2000"))

_reranker_singleton = None


def get_reranker():
    """Load the ONNX cross-encoder once. First call downloads it (MODEL_CACHE_DIR pins where)."""
    global _reranker_singleton
    if _reranker_singleton is None:
        from fastembed.rerank.cross_encoder import TextCrossEncoder

        _reranker_singleton = TextCrossEncoder(
            model_name=RERANK_MODEL, cache_dir=os.getenv("MODEL_CACHE_DIR") or None
        )
    return _reranker_singleton


def rerank_input_text(hit: dict, max_chars: int = RERANK_INPUT_CHARS) -> str:
    """The string the cross-encoder scores for one hit — NOT the string the LLM reads.

    Decide what belongs in the 512-token window. Candidates: the raw chunk head; the
    verse line plus the head of the commentary; a header naming the commentator. The
    head is not obviously the most relevant part of a 35k-char commentary, and this
    function is where that judgement lives. Write down what you chose and why.
    """

    commentator  = hit["meta"]["commentator"]
    verse_id     = hit["meta"]["_id"]
    chapter = hit["meta"]["chapter"]
    text = hit["text"][:max_chars]
    return f"{commentator} on {verse_id} ({chapter}): {text}"



    


def rerank_hits(query: str, hits: list[dict], top_k: int, pool: int = RERANK_POOL) -> list[dict]:
    """Score the top `pool` fused hits against the query, return the best `top_k`.

    Input `hits` is the RRF-ordered list from retrieve_hybrid, richest first. Score
    only the first `pool` of them (cost is linear in pool); the tail keeps its fused
    order and is used only to pad if pool < top_k.

    On each returned hit, set:
        rerank_score     the cross-encoder score (higher = more relevant)
        pre_rerank_rank  its 1-based position BEFORE reranking

    Keep `found_by` untouched. It records which leg surfaced the chunk, which stays
    true after reordering and is what leg_attribution counts.

    The subtlety: the cross-encoder scores CHUNKS, the metrics count VERSES. Nothing
    stops it from putting five commentaries on one verse in the top 5, which is a worse
    answer and a worse recall@5 than five different verses. Decide whether this function
    enforces verse diversity or leaves that to the caller — and say which in the label of
    the results.csv row, because the two choices are not comparable.
    """
    if hits is None:
        return []
    reranker = get_reranker()
    scores = reranker.rerank(query, [rerank_input_text(hit) for hit in hits[:pool]])
    ranking = [(i, score) for i, score in enumerate(scores)]
    ranking.sort(key=lambda x: x[1], reverse=True)

    return [hits[i] for i,score in ranking[:top_k]]
