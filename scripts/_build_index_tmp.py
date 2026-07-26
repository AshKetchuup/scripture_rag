"""TEMPORARY resumable indexer — works around a 5-minute command cap.

Embeds only the chunks not already in Chroma, stops after TIME_BUDGET seconds,
and exits cleanly so it can be re-invoked until done. Delete when finished.
"""

import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import embeddings as rag  # noqa: E402

TIME_BUDGET = float(os.getenv("INDEX_TIME_BUDGET", "200"))
BATCH = 128

started = time.time()
documents = rag.load_documents()
collection = rag.get_chroma_collection()
existing = set(collection.get(include=[])["ids"])
todo = [d for d in documents if d.doc_id not in existing]
print(f"[index] {len(existing)}/{len(documents)} already stored; {len(todo)} to go", flush=True)

done = 0
for start in range(0, len(todo), BATCH):
    if time.time() - started > TIME_BUDGET:
        print("[index] time budget hit — re-run to continue", flush=True)
        break
    batch = todo[start : start + BATCH]
    vectors = rag.embed_texts([d.get_content() for d in batch])
    collection.add(
        ids=[d.doc_id for d in batch],
        embeddings=vectors,
        documents=[d.get_content() for d in batch],
        metadatas=[d.metadata for d in batch],
    )
    done += len(batch)
    print(f"[index]   +{done} this run ({collection.count()}/{len(documents)} total)", flush=True)

print(f"[index] collection.count() = {collection.count()} / {len(documents)}", flush=True)
