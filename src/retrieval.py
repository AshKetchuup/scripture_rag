"""
Week 3 — hybrid retrieval + query filters. WRITE THESE BY HAND.

This sits ON TOP of the dense `retrieve()` in embeddings.py. Goal: fix the failure
classes you found —
  * verse refs ("interpret 18.66")      -> BM25 / verse metadata-filter
  * commentator names ("what Shankara says") -> commentator metadata-filter
      (the name is in METADATA, not the text — neither dense nor BM25 can match it)
  * rare Sanskrit terms                  -> BM25 wins
while keeping dense strength for themes/paraphrase. Combine dense + BM25 with RRF.

KEEP embeddings.retrieve() intact so the eval harness can A/B `dense` vs `hybrid`.
retrieve_hybrid() must return the SAME shape as embeddings.retrieve():
    list of {"text": str, "meta": dict, "distance": float}
so it's a drop-in for the pipeline and the runner.

Deps: `rank-bm25` (already in requirements). `from rank_bm25 import BM25Okapi`.
"""

from __future__ import annotations

import re

import embeddings as rag

# "18.66", "2:47", etc.  ->  (chapter, verse)
VERSE_REF_RE = re.compile(r"\b(\d{1,2})[.:](\d{1,3})\b")

# commentator NAME in the query -> your metadata key (see COMMENTATOR_KEYS)
COMMENTATOR_ALIASES = {
    "shankara": "sankar", "shankaracharya": "sankar", "shankar": "sankar", "adi shankara": "sankar",
    "ramanuja": "raman",
    "abhinavagupta": "abhinav", "abhinava gupta": "abhinav", "abhinava": "abhinav",
    "prabhupada": "prabhu", "bhaktivedanta": "prabhu",
    "sivananda": "siva",
}

_bm25_index = None       # cache: the BM25Okapi object
_bm25_doc_ids = None      # cache: doc_id per BM25 corpus row (parallel to the index)

