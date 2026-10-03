"""
Windowed dense retrieval ("small-to-big") — plumbing + stubs.

THE PROBLEM. bge reads at most 512 tokens and silently drops the rest. Measured with
bge's own tokenizer over the 3,576 chunks:

    commentator  chunks > 512   share of their tokens never embedded
    prabhu       215 / 700      24.7%
    sankar        70 / 719      18.1%     BG18.66::sankar is 8,279 tokens -> 94% unseen
    siva          98 / 719       9.6%
    raman         63 / 719       7.8%
    abhinav       15 / 719       4.1%
    all          461            15.1% of all tokens

BM25 has no length limit, so only the DENSE leg is blind to this text.

THE DESIGN. Split each long chunk into windows that fit the model, embed every window,
then collapse window hits back to their parent chunk at query time. The parent text is
what the LLM reads. Windows live in their OWN Chroma collection, so BM25, RRF, the eval
and every caller still see the same parent chunk ids; only the dense leg changes.

    DENSE_UNIT=chunk   (default) dense leg queries the parent collection, as before
    DENSE_UNIT=window  dense leg queries the window collection, then collapses to parents

Build the window index:  DENSE_UNIT=window python scripts/build_index.py
Measure:                 python eval/run.py --method hybrid --dense-unit window

The two functions that decide WHAT gets embedded and HOW window scores become a parent
score are yours to write (AGENTS.md): split_into_windows() and collapse_to_parents().
Everything else here is plumbing and is implemented.
"""

from __future__ import annotations

import os
from collections import Counter

import embeddings as rag

DENSE_UNIT = os.getenv("DENSE_UNIT", "chunk").lower()  # read at call time: eval/run.py overrides it

WINDOW_COLLECTION_NAME = f"{rag.CHROMA_COLLECTION_NAME}_windows"
WINDOW_MAX_TOKENS = int(os.getenv("WINDOW_MAX_TOKENS", "512"))  # bge's hard limit, incl. [CLS]/[SEP]
WINDOW_OVERLAP_TOKENS = int(os.getenv("WINDOW_OVERLAP_TOKENS", "64"))

# One 8k-token parent yields ~20 windows, all of which may rank near each other. Fetch
# this many windows per wanted parent so a single long commentary cannot fill the pool.
WINDOW_OVERFETCH = int(os.getenv("WINDOW_OVERFETCH", "4"))

_tokenizer_singleton = None


def bge_tokenizer():
    """bge's own WordPiece tokenizer with truncation OFF, so long texts count in full.

    `encode(text).offsets` maps each token back to a (start, end) character span, which
    is how a token-budgeted window becomes a slice of the original string. Counts include
    the [CLS]/[SEP] specials the model adds, so `len(encode(t).ids) <= 512` means "fits".
    """
    global _tokenizer_singleton
    if _tokenizer_singleton is None:
        if rag.LOCAL_EMBED_BACKEND != "fastembed":
            raise RuntimeError("bge_tokenizer() needs LOCAL_EMBED_BACKEND=fastembed")
        from tokenizers import Tokenizer

        # Copy, don't mutate: the embedder relies on its own 512 truncation.
        source = rag.local_embedder().model.tokenizer
        _tokenizer_singleton = Tokenizer.from_str(source.to_str())
        _tokenizer_singleton.no_truncation()
        _tokenizer_singleton.no_padding()
    return _tokenizer_singleton


def split_into_windows(
    document: rag.Document,
    tokenizer,
    max_tokens: int = WINDOW_MAX_TOKENS,
    overlap_tokens: int = WINDOW_OVERLAP_TOKENS,
) -> list[rag.Document]:
    """Split one parent chunk into windows that each fit the embedding model.

    Contract (index_windows() checks the first two and reports violations):
      - every window's text tokenizes to <= max_tokens (measure with `tokenizer`)
      - window doc_id is f"{document.doc_id}#{i}", i = 0, 1, 2, ...
      - window metadata = the parent's metadata (so Chroma `where` filters still work)
        plus {"parent_id": document.doc_id, "window": i}
      - a chunk that already fits returns exactly one window, "#0"

    Decisions that are yours:
      - What every window carries so it still knows what it is about. The parent text
        starts with the verse id + transliteration; window #7 of Shankara's 18.66 has
        neither unless you add a header (verse id, commentator, the verse line?). The
        header spends tokens from every window's budget.
      - Where to cut: fixed token counts, or snap to sentence/paragraph boundaries?
      - Overlap: so a sentence that straddles a cut is whole in at least one window.
    """
    raise NotImplementedError


def collapse_to_parents(
    window_ids: list[str],
    distances: list[float],
    metadatas: list[dict],
) -> tuple[list[str], dict[str, float]]:
    """Turn ranked WINDOW hits into ranked PARENT chunk ids.

    Input is Chroma's answer for the window collection: ids like "BG18.66::sankar#3",
    cosine DISTANCES (lower = closer), ascending, and metadatas carrying "parent_id".

    Return (parent_ids ranked best-first, {parent_id: distance}) — the same shape as
    retrieval.dense_candidates(), so RRF and the hit dicts consume it unchanged. Each
    parent appears once.

    The decision that is yours: how window evidence becomes ONE parent score. Best
    window only? Or reward a parent that matches in several windows — which then favours
    long commentaries simply for having more windows? Whatever you pick, the distance you
    return is what shows up as hit["distance"].
    """
    raise NotImplementedError


def get_window_collection():
    import chromadb

    client = chromadb.PersistentClient(path=str(rag.CHROMA_PERSIST_DIR))
    return client.get_or_create_collection(name=WINDOW_COLLECTION_NAME, metadata={"hnsw:space": "cosine"})


def index_windows(documents: list[rag.Document]) -> None:
    """Window every parent chunk, embed the windows, store them. Skips if already built."""
    collection = get_window_collection()
    if collection.count() > 0:
        print(f"[windows] Chroma already has {collection.count()} windows — skipping embed/store.")
        return

    tokenizer = bge_tokenizer()
    windows: list[rag.Document] = []
    oversized = []
    for document in documents:
        for window in split_into_windows(document, tokenizer):
            windows.append(window)
            if len(tokenizer.encode(window.text).ids) > WINDOW_MAX_TOKENS:
                oversized.append(window.doc_id)

    bad_ids = [w.doc_id for w in windows if "parent_id" not in w.metadata or "#" not in w.doc_id]
    if bad_ids:
        raise ValueError(f"windows missing parent_id or '#i' id suffix, e.g. {bad_ids[:3]}")
    if oversized:
        print(f"[windows] WARNING {len(oversized)} windows exceed {WINDOW_MAX_TOKENS} tokens "
              f"and will be truncated by bge, e.g. {oversized[:3]}")

    per_commentator = Counter(w.metadata.get("commentator") for w in windows)
    print(f"[windows] {len(documents)} chunks -> {len(windows)} windows  {dict(per_commentator)}")

    for start in range(0, len(windows), rag.EMBEDDING_BATCH_SIZE):
        batch = windows[start : start + rag.EMBEDDING_BATCH_SIZE]
        vectors = rag.embed_texts([w.text for w in batch])
        collection.add(
            ids=[w.doc_id for w in batch],
            embeddings=vectors,
            documents=[w.text for w in batch],
            metadatas=[w.metadata for w in batch],
        )
        print(f"[windows]   embedded {min(start + len(batch), len(windows))}/{len(windows)}", end="\r")
    print(f"\n[windows] Stored {collection.count()} windows in {rag.CHROMA_PERSIST_DIR}")


def dense_parent_candidates(query: str, pool: int, where: dict | None) -> tuple[list[str], dict[str, float]]:
    """Dense leg over windows, collapsed to parents. Drop-in for retrieval.dense_candidates."""
    collection = get_window_collection()
    if collection.count() == 0:
        raise RuntimeError("Window index is empty — build it: DENSE_UNIT=window python scripts/build_index.py")

    results = collection.query(
        query_embeddings=[rag.embed_query(query)],
        n_results=min(pool * WINDOW_OVERFETCH, collection.count()),
        where=where,
        include=["distances", "metadatas"],
    )
    parent_ids, distances = collapse_to_parents(
        results["ids"][0], results["distances"][0], results["metadatas"][0]
    )
    parent_ids = parent_ids[:pool]
    return parent_ids, {parent_id: distances[parent_id] for parent_id in parent_ids}


def retrieve_windowed(collection, query: str, top_k: int) -> list[dict]:
    """rag.retrieve() over windows: ranks parents by window evidence, returns PARENT text."""
    parent_ids, distances = dense_parent_candidates(query, top_k, where=None)
    if not parent_ids:
        return []
    stored = collection.get(ids=parent_ids, include=["documents", "metadatas"])
    by_id = {doc_id: (text, meta) for doc_id, text, meta in zip(stored["ids"], stored["documents"], stored["metadatas"])}
    return [
        {"text": by_id[pid][0], "meta": by_id[pid][1], "distance": distances[pid]}
        for pid in parent_ids
        if pid in by_id
    ]
