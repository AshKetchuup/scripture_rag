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
    seen: set[str] = set()
    ranked: list[str] = []
    for hit in hits:
        verse_id = hit["meta"]["_id"]
        if verse_id not in seen:
            seen.add(verse_id)
            ranked.append(verse_id)
    return ranked


def recall_at_k(ranked_verse_ids: list[str], expected_verse_ids: list[str], k: int) -> float:
    """Of the expected verses, how many appear in the top-k retrieved?

        recall@k = |set(top_k) ∩ set(expected)| / |set(expected)|

    - Look only at ranked_verse_ids[:k].
    - For a single expected verse this is 1.0 (found in top-k) or 0.0 (not).
    - The overall metric = mean of recall@k over every question.
    """
    intersect = set(ranked_verse_ids[:k]) & set(expected_verse_ids)
    return len(intersect) / len(expected_verse_ids)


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


# ============================================================================
# WEEK 3 — HYBRID DIAGNOSTICS.  Same deal: specs here, you write the bodies.
#
# recall@k and MRR tell you *whether* hybrid is better. These tell you *why* —
# which is the part that survives an interview question. Each is deliberately
# small; the thinking is in the edge cases the docstring calls out.
#
# run.py already collects the inputs and writes the outputs to results.csv; it
# degrades to a blank cell for any stat still raising NotImplementedError, so
# you can implement them one at a time and re-run.
# ============================================================================


def first_hit_rank(ranked_verse_ids: list[str], expected_verse_ids: list[str]) -> int | None:
    """1-based rank of the FIRST expected verse in the ranking, or None if absent.

    This is just the position that reciprocal_rank already finds internally:
        reciprocal_rank(...) == 1 / first_hit_rank(...)   (and 0.0 when None)

    Why report it separately when you already have MRR: MRR is an average of
    reciprocals, so it is dominated by rank-1 hits (1 -> 1.0, 2 -> 0.5, 10 -> 0.1).
    A change from rank 8 to rank 4 barely moves MRR but is a real improvement a
    user would feel. Mean first-hit rank shows that movement plainly.

    IMPORTANT: the mean over questions must be taken over the FOUND ones only
    (rank is undefined when the verse never appears). Averaging with None coerced
    to 0 would make a total miss look like the best possible rank; substituting k+1
    is a defensible alternative but you must then say so in the label. Report the
    found-only mean alongside recall@k, which is what tells you how many were found.
    """
    for i, verse_id in enumerate(ranked_verse_ids, 1):
        if verse_id in expected_verse_ids:
            return i
    return None

def leg_attribution(hits: list[dict], expected_verse_ids: list[str], k: int) -> dict[str, int]:
    """Which retrieval leg surfaced the CORRECT verses: {"dense": n, "bm25": n, "both": n}.

    This is the stat that justifies hybrid existing. If every correct verse is
    tagged "dense", BM25 is dead weight and you should say so in results.csv.
    "bm25" hits are the ones dense retrieval alone would have missed entirely —
    typically your verse-ref and sanskrit-term questions.

    Input: `hits` is the retriever's raw CHUNK list; each hybrid hit has
    hit["found_by"] in {"dense", "bm25", "both"} and hit["meta"]["_id"].

    The subtlety (same trap as dedupe_to_verses): count VERSES, not chunks. One
    correct verse with 5 retrieved commentaries must contribute 1, not 5, or a
    single popular verse swamps the totals. Walk the hits in rank order, take each
    verse's FIRST occurrence as its representative, keep only verses that are both
    in expected_verse_ids and inside the top-k *verses*, and tally that
    representative's found_by.

    Note the asymmetry you're measuring: "both" means the legs agreed, which is
    evidence the fusion is stable, not evidence BM25 was necessary. Only "bm25"
    counts as BM25 earning its keep.

    Dense-only runs have no "found_by" key — return {} so run.py leaves the cells
    blank rather than reporting a fake 100% dense.
    """
    
    attribution_dict = {"dense": 0, "bm25": 0, "both": 0, "graph": 0}
    ranked_verse_ids = set(dedupe_to_verses(hits))
    unique_seen = 0
    for i, hit in enumerate(hits):
        if unique_seen >= k:
            break
        verse_id = hit["meta"]["_id"]
        if verse_id in expected_verse_ids and verse_id in ranked_verse_ids:
            found_by = hit.get("found_by")
            if found_by in attribution_dict:
                attribution_dict[found_by] += 1
                unique_seen+=1
            ranked_verse_ids.remove(verse_id) 

    return attribution_dict

    

def filter_outcome(filters: dict, expected_verse_ids: list[str]) -> str:
    """Did the parsed metadata filter help, do nothing, or destroy the query?

    Return exactly one of:
        "none"      — filters == {}; the query had no parseable constraint.
        "consistent"— a filter fired and EVERY expected verse still satisfies it.
        "excluded"  — a filter fired and it rules out at least one expected verse.

    "excluded" is the dangerous one and the reason this stat exists: a hard `where`
    clause cannot be recovered from downstream. No amount of good ranking saves a
    query whose gold verse was filtered out of the candidate pool before scoring.
    Exactly this bug (stale chat history overriding the live question's filter,
    pinning the query to the wrong chapter) made the app insist Shankara never
    commented on 18.66. A non-zero "excluded" count is a red flag, not a metric to
    optimise away by disabling filters.

    Only `chapter` and `verse` are checkable here — parse them out of ids shaped
    like "BG18.66". You CANNOT check `commentator`: golden.jsonl is verse-level and
    carries no commentator, so a commentator filter is never counted as excluding.
    That's a known blind spot; note it rather than pretending the number is complete.
    """
    if not filters:
        return "none"
    else:
        for verse_id in expected_verse_ids:
            chapter, verse = map(int, verse_id[2:].split("."))
            if "chapter" in filters and chapter != filters["chapter"]:
                return "excluded"
            if "verse" in filters and verse != filters["verse"]:
                return "excluded"
        return "consistent"




        

