"""Access to the real Jnana retrieval stack from inside the benchmark.

The benchmark must measure the product, not a re-implementation of it, so this imports
`src/embeddings.py` and `src/retrieval.py` as they are and adds nothing to the retrieval
logic. It only (a) puts `src/` on sys.path the way the app does, (b) opens the Chroma
collection once per process, building it if it is empty, and (c) indexes the raw
documents by verse for exact lookups.
"""

from __future__ import annotations

import re
import sys
from functools import lru_cache
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import embeddings as rag  # noqa: E402  (needs SRC_DIR on sys.path)
import retrieval  # noqa: E402


@lru_cache(maxsize=1)
def documents() -> tuple[rag.Document, ...]:
    return tuple(rag.load_documents())


@lru_cache(maxsize=1)
def by_verse() -> dict[str, dict[str, rag.Document]]:
    """{"BG2.47": {"sankar": Document, "raman": Document, ...}}"""
    index: dict[str, dict[str, rag.Document]] = {}
    for document in documents():
        meta = document.metadata
        index.setdefault(meta["_id"], {})[meta["commentator"]] = document
    return index


def verse_exists(chapter: int, verse: int) -> bool:
    return f"BG{chapter}.{verse}" in by_verse()


def passage_text(verse_id: str, commentator_key: str) -> str | None:
    """The stored chunk text for one (verse, commentator), or None if there is no such chunk."""
    document = by_verse().get(verse_id, {}).get(commentator_key)
    return document.text if document else None


# ---- commentator names ---------------------------------------------------------------------
# Reuses the retriever's own alias table, so "Ramanuja", "Sri Shankaracharya" and "Swami Sivananda"
# resolve the way the product resolves them.
_ALIASES = retrieval.COMMENTATOR_ALIASES
_BY_LENGTH = sorted(_ALIASES.items(), key=lambda item: len(item[0]), reverse=True)  # longest alias first
_ALIAS_RES = [(re.compile(rf"\b{re.escape(alias)}\w*"), key) for alias, key in _BY_LENGTH]


def resolve_commentator(name: str) -> str | None:
    """'Shankara' / 'Sri Shankaracharya' / 'Prabhupada' -> storage key ('sankar', 'prabhu'), else None."""
    lowered = name.strip().lower()
    if lowered in _ALIASES:
        return _ALIASES[lowered]
    for pattern, key in _ALIAS_RES:
        if pattern.search(lowered):
            return key
    return None


def commentators_in(text: str) -> list[str]:
    """Storage keys of the commentators mentioned in free text, in order of first mention."""
    lowered = text.lower()
    found: list[tuple[int, str]] = []
    for pattern, key in _ALIAS_RES:
        match = pattern.search(lowered)
        if match:
            found.append((match.start(), key))
    ordered: list[str] = []
    for _position, key in sorted(found):
        if key not in ordered:
            ordered.append(key)
    return ordered


@lru_cache(maxsize=1)
def collection():
    """The Chroma collection, indexed on first use if it is empty.

    Indexing uses whatever LOCAL_EMBED_BACKEND says, so a run on a machine with the real
    bge model and a run with the offline `hashing` backend are different systems. The
    backend is recorded on the DB fingerprint for exactly that reason."""
    col = rag.get_chroma_collection()
    if col.count() == 0:
        rag.index_documents(col, list(documents()))
    return col


def reset_caches() -> None:
    """For tests that point the index somewhere else."""
    collection.cache_clear()
    documents.cache_clear()
    by_verse.cache_clear()
