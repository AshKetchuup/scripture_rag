"""
Retrieval metrics — WRITE THESE BY HAND. Understanding them IS the point
(your roadmap: "do NOT let AI write these"). Each docstring is the full spec;
delete the `raise NotImplementedError` once you've implemented it.

All three operate on a DEDUPED, ranked list of unique verse ids (e.g.
["BG2.47", "BG18.66", ...]) — see dedupe_to_verses below for why.
"""

from __future__ import annotations


def dedupe_to_verses(hits: list[dict]) -> list[str]:
    """Collapse ranked retrieval hits (chunks) -> ranked unique VERSE ids.

    Input:  hits = the ranked list your retriever returns; each is a dict with
            hits[i]["meta"]["_id"] == a verse id like "BG18.66".
    Output: the verse ids in rank order, KEEPING each verse's FIRST (best-rank)
            occurrence and DROPPING later duplicate chunks of the same verse.

    Why: you store 5 chunks per verse (one per commentator). The top-5 chunks
    might all be the SAME verse. Metrics must be verse-level, or recall is
    inflated and MRR is wrong. This dedup is the subtle, important step.

    Example: hits verse ids = [BG2.47, BG2.47, BG18.66, BG2.47, BG9.26]
             -> returns        [BG2.47, BG18.66, BG9.26]
    """
    verse_set = {hit["meta"]["_id"] for hit in hits}
    return list(verse_set)


def recall_at_k(ranked_verse_ids: list[str], expected_verse_ids: list[str], k: int) -> float:
    """Of the expected verses, how many appear in the top-k retrieved?

        recall@k = |set(top_k) ∩ set(expected)| / |set(expected)|

    - Look only at ranked_verse_ids[:k].
    - For a single expected verse this is 1.0 (found in top-k) or 0.0 (not).
    - The overall metric = mean of recall@k over every question.
    """
    intersect = set(ranked_verse_ids[:k]) & set(expected_verse_ids)
    return len(intersect) / len(expected_verse_ids
    raise NotImplementedError("recall_at_k: fraction of expected verses present in the top k")


def reciprocal_rank(ranked_verse_ids: list[str], expected_verse_ids: list[str]) -> float:
    """1 / (1-based position of the FIRST expected verse), else 0.0.

    - Walk ranked_verse_ids from the top with positions 1, 2, 3, ...
    - Return 1/position at the first hit (pos 1 -> 1.0, pos 3 -> 0.333...).
    - Return 0.0 if no expected verse appears at all.
    - MRR (Mean Reciprocal Rank) = mean of this over every question (done in run.py).
    """
    ary = [i for i, v in enumerate(ranked_verse_ids, 1) if v in expected_verse_ids]
    if ary:
        return 1.0 / ary[0]
    else:
        return 0.0

