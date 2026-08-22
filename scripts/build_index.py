"""Build (or verify) the Chroma index that gets baked into the deploy image.

    python scripts/build_index.py

This runs inside `docker build` (see Dockerfile), so "good enough" is not an option:
whatever it leaves behind ships in the image. An interrupted build once served a short
index for real — 2688 of 3576 chunks, recall@5 0.2271 instead of 0.2875.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import embeddings as rag  # noqa: E402


def main() -> None:
    """Index every corpus document, skipping the work only when the index is COMPLETE.

    Skipping is safe precisely because completeness means an exact chunk count:
    rag.index_documents resumes a partial index and raises unless it finishes at the
    full count, so nothing here can mistake a half-built index for a finished one.
    """
    documents = rag.load_documents()
    if not documents:
        raise RuntimeError(f"No corpus documents found in {rag.RAW_DATA_DIR}")

    collection = rag.get_chroma_collection()
    index_is_complete = collection.count() == len(documents)
    if not index_is_complete:
        rag.index_documents(collection, documents)

    print(f"[index] verified {collection.count()} chunks", flush=True)


if __name__ == "__main__":
    main()
