"""
Bhagavad Gita RAG — end-to-end pipeline (load -> embed -> Chroma -> retrieve -> answer).

Run:  python src/embeddings.py

Embeddings are LOCAL by default (free, fast, no API, no rate limits). Generation
uses a hosted LLM (Gemini by default). Set via .env:

  EMBEDDING_PROVIDER   = local | openai            (default: local)
  LOCAL_EMBED_BACKEND  = fastembed | sentence-transformers | hashing  (default: fastembed)
  EMBEDDING_MODEL      = e.g. BAAI/bge-base-en-v1.5
  LLM_PROVIDER         = gemini | openai            (default: gemini)

Excellent local models (fastembed-supported): BAAI/bge-base-en-v1.5 (default),
BAAI/bge-large-en-v1.5, mixedbread-ai/mxbai-embed-large-v1,
nomic-ai/nomic-embed-text-v1.5. For ANY HuggingFace model, set
LOCAL_EMBED_BACKEND=sentence-transformers (pip install sentence-transformers).

NOTE: fastembed / sentence-transformers download the model once from HuggingFace,
so they need open internet. In a FIREWALLED / proxied container, use
LOCAL_EMBED_BACKEND=hashing — an offline lexical embedding (no download) that lets
load->embed->retrieve run anywhere. Generation still needs a reachable LLM API;
main() degrades gracefully and just prints the retrieved sources if it's blocked.
"""

import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

import chromadb
import numpy as np
from dotenv import load_dotenv
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

load_dotenv()


@dataclass
class Document:
    """Minimal retrievable unit (drop-in for the one field we used from llama-index)."""

    text: str
    doc_id: str
    metadata: dict
    embedding: list[float] | None = None

    def get_content(self) -> str:
        return self.text


REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = REPO_ROOT / "data" / "raw"
CHROMA_PERSIST_DIR = REPO_ROOT / "data" / "processed" / "chroma"
CHROMA_COLLECTION_NAME = os.getenv("COLLECTION_NAME", "gita")

VERSE_TEXT_FIELDS = ["_id", "chapter", "verse", "transliteration"]
COMMENTATOR_KEYS = ["raman", "sankar", "prabhu", "abhinav", "siva"]
DOCUMENT_METADATA_FIELDS = ["_id", "chapter", "verse"]

# ---- providers ----
EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "local").lower()
LOCAL_EMBED_BACKEND = os.getenv("LOCAL_EMBED_BACKEND", "fastembed").lower()
CHAT_PROVIDER = os.getenv("LLM_PROVIDER", "gemini").lower()

DEFAULT_EMBEDDING_MODEL_BY_PROVIDER = {
    "local": "BAAI/bge-base-en-v1.5",
    "openai": "text-embedding-3-large",
}
DEFAULT_CHAT_MODEL_BY_PROVIDER = {"gemini": "gemini-2.0-flash", "openai": "gpt-4o"}

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL") or DEFAULT_EMBEDDING_MODEL_BY_PROVIDER.get(
    EMBEDDING_PROVIDER, "BAAI/bge-base-en-v1.5"
)
CHAT_MODEL = os.getenv("LLM_MODEL") or DEFAULT_CHAT_MODEL_BY_PROVIDER.get(CHAT_PROVIDER, "gemini-2.0-flash")

_embedding_dimensions_raw = os.getenv("EMBEDDING_DIMENSIONS", "").strip()
EMBEDDING_DIMENSIONS: int | None = int(_embedding_dimensions_raw) if _embedding_dimensions_raw else None

EMBEDDING_BATCH_SIZE_BY_PROVIDER = {"local": 256, "openai": 100}
EMBEDDING_BATCH_SIZE = EMBEDDING_BATCH_SIZE_BY_PROVIDER.get(EMBEDDING_PROVIDER, 128)

# Cap per-text length so hosted providers never exceed their input token limit
# (OpenAI 8191 tok). Local models auto-truncate, so this is just a safety net.
MAX_EMBED_CHARS_BY_PROVIDER = {"local": 20000, "openai": 24000}
MAX_EMBED_CHARS = MAX_EMBED_CHARS_BY_PROVIDER.get(EMBEDDING_PROVIDER, 20000)

# 'hashing' backend: offline lexical embedding (hashed token counts, L2-normed).
# No model download -> runs in firewalled envs. Crude vs neural, but a real
# keyword baseline. Dim is configurable.
HASHING_DIM = int(os.getenv("HASHING_DIM", "1024"))

CHROMA_INSERT_BATCH_SIZE = 500
RETRIEVAL_TOP_K = int(os.getenv("RETRIEVAL_TOP_K", "5"))

GROUNDED_ANSWER_SYSTEM_PROMPT = (
    "You answer questions about the Bhagavad Gita using ONLY the provided context "
    "passages. Cite every claim as (chapter.verse, commentator). If the answer is not "
    "in the context, say 'That is not in my sources.' Never invent verses or numbers."
)


# ----------------------------------------------------------------------------
# Clients / models (all lazy — importing this module needs no keys or downloads)
# ----------------------------------------------------------------------------
def openai_client():
    from openai import OpenAI

    return OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


_gemini_client_singleton = None


def gemini_client():
    global _gemini_client_singleton
    if _gemini_client_singleton is None:
        from google import genai

        _gemini_client_singleton = genai.Client(api_key=os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))
    return _gemini_client_singleton


_local_embedder_singleton = None


def local_embedder():
    """Load the neural local embedding model once. First call downloads it from HuggingFace."""
    global _local_embedder_singleton
    if _local_embedder_singleton is None:
        if LOCAL_EMBED_BACKEND == "sentence-transformers":
            from sentence_transformers import SentenceTransformer

            _local_embedder_singleton = SentenceTransformer(EMBEDDING_MODEL)
        else:
            from fastembed import TextEmbedding

            _local_embedder_singleton = TextEmbedding(model_name=EMBEDDING_MODEL)
    return _local_embedder_singleton


# ----------------------------------------------------------------------------
# 1. Load raw verses -> one Document per (verse, commentator)
# ----------------------------------------------------------------------------
def field_value_to_text(value) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return "\n".join(str(inner_value) for inner_value in value.values())
    return json.dumps(value)


def load_documents() -> list[Document]:
    documents = []
    for file_path in sorted(RAW_DATA_DIR.glob("*.json")):
        with open(file_path, "r", encoding="utf-8") as f:
            verse_data = json.load(f)

        verse_text = "\n".join(
            field_value_to_text(verse_data[field]) for field in VERSE_TEXT_FIELDS if field in verse_data
        )
        verse_id = verse_data.get("_id", file_path.stem)

        for commentator in COMMENTATOR_KEYS:
            commentary = verse_data.get(commentator)
            if not commentary:
                continue
            commentary_text = "\n".join(str(commentary[key]) for key in ("et", "ec") if key in commentary)
            text = f"{verse_text}\n{commentary_text}".strip()
            if not text:
                continue
            documents.append(
                Document(
                    text=text,
                    doc_id=f"{verse_id}::{commentator}",
                    metadata={
                        "source": file_path.name,
                        "commentator": commentator,
                        **{field: verse_data[field] for field in DOCUMENT_METADATA_FIELDS if field in verse_data},
                    },
                )
            )
    return documents


# ----------------------------------------------------------------------------
# 2. Embed — local (fastembed / sentence-transformers / hashing) or OpenAI
# ----------------------------------------------------------------------------
def is_retryable_error(exc: Exception) -> bool:
    try:
        from google.genai.errors import ClientError

        if isinstance(exc, ClientError) and exc.code == 429:
            return True
    except ImportError:
        pass
    return "rate limit" in str(exc).lower() or "429" in str(exc)


def hash_embed(texts: list[str]) -> list[list[float]]:
    """Offline lexical embedding: L2-normalized hashed token counts. No downloads."""
    vectors = []
    for text in texts:
        vector = np.zeros(HASHING_DIM, dtype=np.float32)
        for token in re.findall(r"[a-z0-9]+", text.lower()):
            index = int(hashlib.md5(token.encode()).hexdigest(), 16) % HASHING_DIM
            vector[index] += 1.0
        norm = float(np.linalg.norm(vector))
        if norm > 0.0:
            vector /= norm
        vectors.append(vector.tolist())
    return vectors


@retry(
    retry=retry_if_exception(is_retryable_error),
    wait=wait_exponential(multiplier=5, min=5, max=90),
    stop=stop_after_attempt(6),
    reraise=True,
)
def embed_texts(texts: list[str], model: str = EMBEDDING_MODEL) -> list[list[float]]:
    texts = [text[:MAX_EMBED_CHARS] for text in texts]

    if EMBEDDING_PROVIDER == "local":
        if LOCAL_EMBED_BACKEND == "hashing":
            return hash_embed(texts)
        embedder = local_embedder()
        if LOCAL_EMBED_BACKEND == "sentence-transformers":
            vectors = embedder.encode(texts, normalize_embeddings=True)
            return [vector.tolist() for vector in vectors]
        return [vector.tolist() for vector in embedder.embed(texts)]

    if EMBEDDING_PROVIDER == "openai":
        kwargs = {"dimensions": EMBEDDING_DIMENSIONS} if EMBEDDING_DIMENSIONS else {}
        response = openai_client().embeddings.create(model=model, input=texts, **kwargs)
        return [item.embedding for item in response.data]

    raise ValueError(f"EMBEDDING_PROVIDER='{EMBEDDING_PROVIDER}' unsupported. Use 'local' or 'openai'.")


# ----------------------------------------------------------------------------
# 3. Chroma: persistent collection; embed + store once, reuse after
# ----------------------------------------------------------------------------
def get_chroma_collection():
    client = chromadb.PersistentClient(path=str(CHROMA_PERSIST_DIR))
    return client.get_or_create_collection(name=CHROMA_COLLECTION_NAME, metadata={"hnsw:space": "cosine"})


def index_documents(collection, documents: list[Document]) -> None:
    if collection.count() > 0:
        print(f"[index] Chroma already has {collection.count()} chunks — skipping embed/store.")
        return

    print(f"[index] Embedding {len(documents)} chunks with '{EMBEDDING_MODEL}' ({EMBEDDING_PROVIDER}/{LOCAL_EMBED_BACKEND}) ...")
    for start in range(0, len(documents), EMBEDDING_BATCH_SIZE):
        batch = documents[start : start + EMBEDDING_BATCH_SIZE]
        vectors = embed_texts([document.get_content() for document in batch])
        for document, vector in zip(batch, vectors):
            document.embedding = vector
        print(f"[index]   embedded {min(start + EMBEDDING_BATCH_SIZE, len(documents))}/{len(documents)}", end="\r")

    print()
    for start in range(0, len(documents), CHROMA_INSERT_BATCH_SIZE):
        batch = documents[start : start + CHROMA_INSERT_BATCH_SIZE]
        collection.add(
            ids=[document.doc_id for document in batch],
            embeddings=[document.embedding for document in batch],
            documents=[document.get_content() for document in batch],
            metadatas=[document.metadata for document in batch],
        )
    print(f"[index] Stored {collection.count()} chunks in {CHROMA_PERSIST_DIR}")


# ----------------------------------------------------------------------------
# 4. Retrieve (embed query -> Chroma similarity search)
# ----------------------------------------------------------------------------
def retrieve(collection, query: str, top_k: int = RETRIEVAL_TOP_K) -> list[dict]:
    query_vector = embed_texts([query])[0]
    results = collection.query(
        query_embeddings=[query_vector], n_results=top_k, include=["documents", "metadatas", "distances"]
    )
    return [
        {"text": text, "meta": metadata, "distance": distance}
        for text, metadata, distance in zip(results["documents"][0], results["metadatas"][0], results["distances"][0])
    ]


# ----------------------------------------------------------------------------
# 5. Generate (grounded answer with citations) — Gemini or OpenAI
# ----------------------------------------------------------------------------
def generate_answer(query: str, hits: list[dict], model: str = CHAT_MODEL) -> str:
    context = "\n\n".join(
        f"[{hit['meta'].get('_id')} · {hit['meta'].get('commentator')}]\n{hit['text']}" for hit in hits
    )
    user_prompt = f"Context:\n{context}\n\nQuestion: {query}\n\nAnswer with citations:"

    if CHAT_PROVIDER == "gemini":
        from google.genai import types

        response = gemini_client().models.generate_content(
            model=model,
            contents=user_prompt,
            config=types.GenerateContentConfig(system_instruction=GROUNDED_ANSWER_SYSTEM_PROMPT, temperature=0.2),
        )
        return response.text

    response = openai_client().chat.completions.create(
        model=model,
        temperature=0.2,
        messages=[
            {"role": "system", "content": GROUNDED_ANSWER_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    )
    return response.choices[0].message.content


def require_generation_key() -> None:
    if CHAT_PROVIDER == "gemini":
        if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
            raise RuntimeError("GEMINI_API_KEY not set (needed for generation). Add it to .env.")
    elif not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY not set (needed for generation). Add it to .env.")


def main() -> None:
    documents = load_documents()
    print(f"[load] {len(documents)} chunks (verse × commentator)")

    collection = get_chroma_collection()
    index_documents(collection, documents)

    query = "What does the Gita say about doing your duty without attachment to the results?"
    hits = retrieve(collection, query)

    print("\n--- retrieved sources ---")
    for hit in hits:
        metadata = hit["meta"]
        print(f"  {metadata.get('_id')} · {str(metadata.get('commentator')):8} (dist {hit['distance']:.3f})")

    print("\n" + "=" * 72)
    print("Q:", query)
    print("=" * 72)
    try:
        require_generation_key()
        print(generate_answer(query, hits))
    except Exception as exc:  # LLM API unreachable (e.g. firewalled) — retrieval already shown above
        print(f"[generation skipped — {type(exc).__name__}: {str(exc)[:160]}]")
        print("Retrieval works. Generation needs a reachable LLM API (run on an open network).")


if __name__ == "__main__":
    main()
