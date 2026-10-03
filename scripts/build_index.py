import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import embeddings as rag  # noqa: E402
import windows  # noqa: E402


def main() -> None:
    documents = rag.load_documents()
    if not documents:
        raise RuntimeError(f"No corpus documents found in {rag.RAW_DATA_DIR}")

    collection = rag.get_chroma_collection()
    if windows.DENSE_UNIT == "window":
        windows.index_windows(documents)

    existing_chunks = collection.count()
    if existing_chunks:
        print(f"[index] verified {existing_chunks} chunks", flush=True)
        return

    rag.index_documents(collection, documents)
    stored_chunks = collection.count()
    if stored_chunks == 0:
        raise RuntimeError("Chroma index build completed without storing any chunks")

    print(f"[index] verified {stored_chunks} chunks", flush=True)


if __name__ == "__main__":
    main()
