"""
Bhagavad Gita RAG — end-to-end pipeline (load -> embed -> Chroma -> retrieve -> answer).

Run:  python src/embeddings.py

FULLY LOCAL by default: local embeddings (fastembed) + local generation (Ollama).
No API keys, no rate limits. Configure via .env:

  EMBEDDING_PROVIDER   = local | ollama | openai   (default: local)
  LOCAL_EMBED_BACKEND  = fastembed | sentence-transformers | hashing  (default: fastembed)
  EMBEDDING_MODEL      = e.g. BAAI/bge-base-en-v1.5
  LLM_PROVIDER         = ollama | openai | gemini  (default: ollama)
  LLM_MODEL            = e.g. llama3.1  (run `ollama pull llama3.1` first)
  OLLAMA_BASE_URL      = http://localhost:11434/v1  (Ollama's OpenAI-compatible endpoint)

Recommended fully-local stack (no keys, no rate limits):
  EMBEDDING_PROVIDER=local  LOCAL_EMBED_BACKEND=fastembed  LLM_PROVIDER=ollama

Ollama setup (once):  install from https://ollama.com  ->  `ollama pull llama3.1`
Ollama speaks an OpenAI-compatible API, so generation reuses the openai SDK — no
extra dependency. Ollama can also serve embeddings (EMBEDDING_PROVIDER=ollama,
e.g. `ollama pull nomic-embed-text`), but fastembed is simpler for bulk.

NOTE: fastembed / sentence-transformers download the model once from HuggingFace.
In a FIREWALLED container use LOCAL_EMBED_BACKEND=hashing (offline, no download).
main() degrades gracefully and prints retrieved sources if generation is unreachable.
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
CHAT_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")

DEFAULT_EMBEDDING_MODEL_BY_PROVIDER = {
    "local": "BAAI/bge-base-en-v1.5",
    "ollama": "nomic-embed-text",
    "openai": "text-embedding-3-large",
}
DEFAULT_CHAT_MODEL_BY_PROVIDER = {"ollama": "llama3.1", "openai": "gpt-4o", "gemini": "gemini-2.0-flash"}

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL") or DEFAULT_EMBEDDING_MODEL_BY_PROVIDER.get(
    EMBEDDING_PROVIDER, "BAAI/bge-base-en-v1.5"
)
CHAT_MODEL = os.getenv("LLM_MODEL") or DEFAULT_CHAT_MODEL_BY_PROVIDER.get(CHAT_PROVIDER, "llama3.1")

_embedding_dimensions_raw = os.getenv("EMBEDDING_DIMENSIONS", "").strip()
EMBEDDING_DIMENSIONS: int | None = int(_embedding_dimensions_raw) if _embedding_dimensions_raw else None

EMBEDDING_BATCH_SIZE_BY_PROVIDER = {"local": 256, "ollama": 64, "openai": 100}
EMBEDDING_BATCH_SIZE = EMBEDDING_BATCH_SIZE_BY_PROVIDER.get(EMBEDDING_PROVIDER, 128)

# Cap per-text length so hosted providers never exceed their input token limit
# (OpenAI 8191 tok; Ollama embed models often ~2-8k). Local models auto-truncate.
MAX_EMBED_CHARS_BY_PROVIDER = {"local": 20000, "ollama": 8000, "openai": 24000}
MAX_EMBED_CHARS = MAX_EMBED_CHARS_BY_PROVIDER.get(EMBEDDING_PROVIDER, 20000)

# 'hashing' backend: offline lexical embedding (hashed token counts, L2-normed).
# No model download -> runs in firewalled envs. Crude vs neural, but a real
# keyword baseline. Dim is configurable.
HASHING_DIM = int(os.getenv("HASHING_DIM", "1024"))

CHROMA_INSERT_BATCH_SIZE = 500
RETRIEVAL_TOP_K = int(os.getenv("RETRIEVAL_TOP_K", "5"))

GROUNDED_ANSWER_SYSTEM_PROMPT = (
    "You are a knowledgeable guide to the Bhagavad Gita. Treat every question as being "
    "about the Gita's teachings — the user need not name the text. Answer using the "
    "provided commentary passages, and cite what you draw on as (chapter.verse, commentator).\n"
    "Always give the most relevant, helpful answer you can from the passages. If they do "
    "not directly address the question, use the closest related teaching and say it is "
    "related rather than a direct answer — do not simply refuse. Only when the passages "
    "are truly unrelated should you note the texts don't speak to it directly, and even "
    "then offer the nearest relevant idea. Never invent verse numbers, quotes, or claims "
    "not supported by the passages."
)


# ----------------------------------------------------------------------------
# Clients / models (all lazy — importing this module needs no keys or downloads)
# ----------------------------------------------------------------------------
def openai_compatible_client(provider: str):
    """OpenAI SDK client pointed at the right endpoint: OpenAI cloud or local Ollama."""
    from openai import OpenAI

    if provider == "ollama":
        # Ollama needs no real key; base URL is its OpenAI-compatible endpoint.
        return OpenAI(base_url=OLLAMA_BASE_URL, api_key="ollama")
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
# 2. Embed — local (fastembed / sentence-transformers / hashing), Ollama, or OpenAI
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

    if EMBEDDING_PROVIDER in ("ollama", "openai"):
        # dimensions is an OpenAI-only param (Ollama ignores/rejects it)
        kwargs = {"dimensions": EMBEDDING_DIMENSIONS} if (EMBEDDING_DIMENSIONS and EMBEDDING_PROVIDER == "openai") else {}
        response = openai_compatible_client(EMBEDDING_PROVIDER).embeddings.create(model=model, input=texts, **kwargs)
        return [item.embedding for item in response.data]

    raise ValueError(f"EMBEDDING_PROVIDER='{EMBEDDING_PROVIDER}' unsupported. Use 'local', 'ollama', or 'openai'.")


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

    label = EMBEDDING_PROVIDER if EMBEDDING_PROVIDER != "local" else f"local/{LOCAL_EMBED_BACKEND}"
    print(f"[index] Embedding {len(documents)} chunks with '{EMBEDDING_MODEL}' ({label}) ...")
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
# 5. Generate (grounded answer with citations) — Ollama / OpenAI / Gemini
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

    # ollama + openai are both OpenAI-compatible chat endpoints
    response = openai_compatible_client(CHAT_PROVIDER).chat.completions.create(
        model=model,
        temperature=0.2,
        messages=[
            {"role": "system", "content": GROUNDED_ANSWER_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    )
    return response.choices[0].message.content


def require_generation_key() -> None:
    if CHAT_PROVIDER == "ollama":
        return  # local, no key needed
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

    query = ("As a student how can I learn subjects quickly, how do I concentrate")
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
    except Exception as exc:  # LLM unreachable (Ollama not running / firewalled) — retrieval already shown
        print(f"[generation skipped — {type(exc).__name__}: {str(exc)[:160]}]")
        print("Retrieval works. For generation: run Ollama (`ollama serve` + `ollama pull llama3.1`), or set a cloud provider.")


if __name__ == "__main__":
    main()
