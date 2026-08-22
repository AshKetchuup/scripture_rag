"""
CLI: ask the Bhagavad Gita RAG one question.

    python scripts/ask.py "How should I act toward the results of my work?"

Builds/loads the index on first run, then retrieves + generates an answer.

Both output streams are re-opened as UTF-8 before anything else happens: answers quote
Sanskrit ("Krsna" with diacritics) and the retrieved passages are IAST, neither of which
a Windows cp1252 console can encode, so print() would otherwise die mid-answer.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import embeddings as rag  # noqa: E402
import retrieval  # noqa: E402

DEFAULT_QUESTION = "How does Ramanuja differ from Shankara when interpreting 18.66"
RULE_WIDTH = 72
MAX_ERROR_CHARS = 160
COMMENTATOR_COLUMN_WIDTH = 8


def main() -> None:
    """Answer the question given on the command line, falling back to DEFAULT_QUESTION.

    Generation is best-effort: a missing API key or an unreachable LLM must not cost the
    user the retrieval they already paid for, so any failure there is reported inline and
    the sources are still printed.
    """
    question = " ".join(sys.argv[1:]).strip() or DEFAULT_QUESTION

    documents = rag.load_documents()
    collection = rag.get_chroma_collection()
    rag.index_documents(collection, documents)

    hits = retrieval.retrieve(collection, question)

    rule = "=" * RULE_WIDTH
    print("\n" + rule)
    print("Q:", question)
    print(rule)
    try:
        rag.require_generation_key()
        print(rag.generate_answer(question, hits))
    except Exception as exc:
        print(f"[generation skipped — {type(exc).__name__}: {str(exc)[:MAX_ERROR_CHARS]}]")

    print("\n--- sources ---")
    for hit in hits:
        meta = hit["meta"]
        commentator = str(meta.get("commentator"))
        print(f"  {meta.get('_id')} · {commentator:{COMMENTATOR_COLUMN_WIDTH}} (dist {hit['distance']:.3f})")


if __name__ == "__main__":
    main()
