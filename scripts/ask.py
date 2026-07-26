"""
CLI: ask the Bhagavad Gita RAG one question.

    python scripts/ask.py "How should I act toward the results of my work?"

Builds/loads the index on first run, then retrieves + generates an answer.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

# Answers quote Sanskrit ("Krsna" with diacritics) and the passages are IAST, neither of
# which a Windows cp1252 console can encode — print() would die mid-answer.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import embeddings as rag  # noqa: E402
import retrieval  # noqa: E402


def main() -> None:
    question = " ".join(sys.argv[1:]).strip() or (
        "How does Ramanuja differ from Shankara when interpreting 18.66"
    )

    documents = rag.load_documents()
    collection = rag.get_chroma_collection()
    rag.index_documents(collection, documents)

    hits = retrieval.retrieve(collection, question)

    print("\n" + "=" * 72)
    print("Q:", question)
    print("=" * 72)
    try:
        rag.require_generation_key()
        print(rag.generate_answer(question, hits))
    except Exception as exc:  # LLM unreachable / no key — still show retrieval
        print(f"[generation skipped — {type(exc).__name__}: {str(exc)[:160]}]")

    print("\n--- sources ---")
    for hit in hits:
        meta = hit["meta"]
        print(f"  {meta.get('_id')} · {str(meta.get('commentator')):8} (dist {hit['distance']:.3f})")


if __name__ == "__main__":
    main()
