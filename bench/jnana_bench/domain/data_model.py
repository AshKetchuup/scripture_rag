"""The Jnana domain "database".

tau-bench domains normally have a mutable DB whose final hash is compared with a gold
state. Answering questions about a text changes nothing, so this DB is deliberately
inert: a fingerprint of the corpus the tools read from. It keeps the framework's DB
check meaningful in one way only ("the tools did not mutate or swap the corpus") and
puts the corpus version into every saved run, which matters when two runs are compared.

The retrieval index itself (Chroma + BM25) is NOT in here. It is read-only, large, and
rebuilt from `data/raw`; the toolkit opens it lazily.
"""

from __future__ import annotations

from pydantic import Field

from tau2.environment.db import DB


class JnanaDB(DB):
    corpus: str = Field(description="Name of the text, e.g. 'bhagavad-gita'")
    chunk_count: int = Field(description="Number of (verse, commentator) chunks in the index")
    verse_count: int = Field(description="Number of distinct verses")
    commentators: list[str] = Field(description="Storage keys of the commentaries, e.g. 'sankar'")
    embedding_backend: str = Field(description="LOCAL_EMBED_BACKEND the index was built with")

    def get_statistics(self) -> dict:
        return {
            "chunks": self.chunk_count,
            "verses": self.verse_count,
            "commentators": len(self.commentators),
            "embedding_backend": self.embedding_backend,
        }
