"""Tools the Jnana agent can call.

Two read-only tools, both thin wrappers over the real retrieval stack:

- `search_passages` is `retrieval.retrieve_hybrid` (dense + BM25 + RRF + parsed filters).
- `get_verse` is an exact lookup that FAILS for a verse that does not exist. That error
  is the benchmark's fabrication probe: an agent asked about "verse 2.99" has been
  handed ground truth that there is none.

Outputs are structured and carry no scores, so a replay of the same call returns the
identical string (the framework replays tool calls when it evaluates a run).
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field

from tau2.environment.toolkit import ToolKitBase, ToolType, is_tool

from jnana_bench import corpus
from jnana_bench.domain.data_model import JnanaDB

MAX_K = 10


class Passage(BaseModel):
    verse_id: str = Field(description="e.g. 'BG2.47'")
    chapter: int
    verse: int
    commentator: str = Field(description="Real name, e.g. 'Shankara'")
    commentator_key: str = Field(description="Storage key, e.g. 'sankar'")
    text: str = Field(description="Romanised Sanskrit, then that commentator's translation and commentary")


def _passage(document) -> Passage:
    meta = document.metadata
    return Passage(
        verse_id=meta["_id"],
        chapter=int(meta["chapter"]),
        verse=int(meta["verse"]),
        commentator=corpus.rag.commentator_name(meta["commentator"]),
        commentator_key=meta["commentator"],
        text=document.text,
    )


def _resolve_commentator(name: str) -> str:
    key = corpus.retrieval.COMMENTATOR_ALIASES.get(name.strip().lower())
    if key is None:
        valid = ", ".join(sorted(corpus.rag.COMMENTATOR_NAMES.values()))
        raise ValueError(f"Unknown commentator '{name}'. The commentaries available are: {valid}")
    return key


class JnanaTools(ToolKitBase):
    """Read-only tools over the Bhagavad Gita corpus."""

    db: JnanaDB

    def __init__(self, db: JnanaDB) -> None:
        super().__init__(db)

    @is_tool(ToolType.READ)
    def search_passages(
        self,
        query: str,
        k: int = 5,
        question: Optional[str] = None,
        context: Optional[str] = None,
    ) -> list[Passage]:
        """
        Search the Bhagavad Gita commentaries and return the best-matching passages.

        Each passage is one commentator's text on one verse. Several commentators can
        come back for the same verse. A verse reference ("2.47", "chapter 4 verse 7") or
        a commentator's name in the query narrows the search to it.

        Args:
            query: What to search for.
            k: How many passages to return (1 to 10).
            question: The user's latest message on its own, if `query` has earlier turns
                folded into it. Verse and commentator filters are read from this.
            context: Earlier user messages. A follow-up such as "what about that verse?"
                inherits the verse or commentator named here.

        Returns:
            Up to k passages, best first.
        """
        if not query or not query.strip():
            raise ValueError("query must not be empty")
        k = max(1, min(int(k), MAX_K))
        hits = corpus.retrieval.retrieve_hybrid(
            corpus.collection(),
            query,
            top_k=k,
            question=question or None,
            context=context or None,
        )
        by_verse = corpus.by_verse()
        passages = []
        for hit in hits:
            meta = hit["meta"]
            document = by_verse[meta["_id"]][meta["commentator"]]
            passages.append(_passage(document))
        return passages

    @is_tool(ToolType.READ)
    def get_verse(
        self,
        chapter: int,
        verse: int,
        commentators: Optional[list[str]] = None,
    ) -> list[Passage]:
        """
        Fetch the exact verse, with the commentary of each available commentator.

        Args:
            chapter: Chapter number (1 to 18).
            verse: Verse number within the chapter.
            commentators: Optionally restrict to some commentators by name
                (Shankara, Ramanuja, Prabhupada, Abhinavagupta, Sivananda).

        Returns:
            One passage per commentator.

        Raises:
            ValueError: If the Gita has no such verse, or a commentator is unknown.
        """
        verse_id = f"BG{int(chapter)}.{int(verse)}"
        chunks = corpus.by_verse().get(verse_id)
        if not chunks:
            raise ValueError(f"There is no verse {chapter}.{verse} in the Bhagavad Gita.")
        keys = [_resolve_commentator(name) for name in commentators] if commentators else sorted(chunks)
        missing = [key for key in keys if key not in chunks]
        if missing:
            raise ValueError(f"No commentary by {', '.join(missing)} on {chapter}.{verse}")
        return [_passage(chunks[key]) for key in keys]
