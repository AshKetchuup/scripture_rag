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
from dashes import strip_dashes, strip_dashes_stream
from dotenv import load_dotenv
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

# LOCALLY .env is the source of truth: without override a stale machine-level var
# silently shadows it, which is how a revoked GEMINI_API_KEY in the Windows user
# environment masked the working key here.
# IN A DEPLOYMENT the opposite must hold — the platform injects real env vars and
# no .env ships, so overriding would let a stray file beat the injected config.
# APP_ENV=production (set in the Dockerfile) flips it.
IS_PRODUCTION = os.getenv("APP_ENV", "").lower() in ("prod", "production")
load_dotenv(override=not IS_PRODUCTION)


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

# The corpus stores commentators as truncated keys. Citing "(18.58, prabhu)" at a reader
# is meaningless, and the model cannot reliably expand them ("sankar" is not Sankara the
# demon-king). Resolve them once, here, and hand the model the real names.
# Unaccented on purpose: these strings reach a Windows cp1252 console via ask.py.
COMMENTATOR_NAMES = {
    "sankar": "Shankara",
    "raman": "Ramanuja",
    "prabhu": "Prabhupada",
    "abhinav": "Abhinavagupta",
    "siva": "Sivananda",
}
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

# ---- asymmetric retrieval ----
# bge-*-v1.5 is trained ASYMMETRICALLY: the QUERY gets an instruction prefix, the
# document does NOT. Embedding both the same way (what this file used to do) puts the
# query in the wrong mode and measurably costs recall — on the 40-question golden set,
# dense recall@5 went 0.2875 -> 0.3833 just by adding the prefix. Documents stay
# un-prefixed, so turning this on needs NO re-index.
#
# Other families use different conventions, and some prefix the DOCUMENT too:
#   e5      "query: " / "passage: "        <- doc-side prefix means a full re-index
#   nomic   "search_query: " / "search_document: "   <- same
# Only bge is auto-enabled for that reason. Set QUERY_INSTRUCTION explicitly to opt in
# for the others, and re-index with the matching document prefix if you do.
def default_query_instruction(model: str) -> str:
    return "Represent this sentence for searching relevant passages: " if "bge" in model.lower() else ""


QUERY_INSTRUCTION = os.getenv("QUERY_INSTRUCTION", default_query_instruction(EMBEDDING_MODEL))

_embedding_dimensions_raw = os.getenv("EMBEDDING_DIMENSIONS", "").strip()
EMBEDDING_DIMENSIONS: int | None = int(_embedding_dimensions_raw) if _embedding_dimensions_raw else None

# A local batch of 256 peaks at ~8 GB RSS (attention is quadratic in the padded
# batch length), which OOM-kills small CI runners; 32 peaks at ~2.3 GB and is no
# slower. Override on memory-constrained machines.
EMBEDDING_BATCH_SIZE_BY_PROVIDER = {"local": 256, "ollama": 64, "openai": 100}
_embedding_batch_size_raw = os.getenv("EMBEDDING_BATCH_SIZE", "").strip()
EMBEDDING_BATCH_SIZE = (
    int(_embedding_batch_size_raw)
    if _embedding_batch_size_raw
    else EMBEDDING_BATCH_SIZE_BY_PROVIDER.get(EMBEDDING_PROVIDER, 128)
)

# Cap per-text length so hosted providers never exceed their input token limit
# (OpenAI 8191 tok; Ollama embed models often ~2-8k). Local models auto-truncate.
MAX_EMBED_CHARS_BY_PROVIDER = {"local": 20000, "ollama": 8000, "openai": 24000}
MAX_EMBED_CHARS = MAX_EMBED_CHARS_BY_PROVIDER.get(EMBEDDING_PROVIDER, 20000)

# 'hashing' backend: offline lexical embedding (hashed token counts, L2-normed).
# No model download -> runs in firewalled envs. Crude vs neural, but a real
# keyword baseline. Dim is configurable.
HASHING_DIM = int(os.getenv("HASHING_DIM", "1024"))

# None lets fastembed pick its default (a temp dir locally). The Dockerfile sets this
# to a baked-in path so the image ships with the weights and never calls out at boot.
MODEL_CACHE_DIR = os.getenv("MODEL_CACHE_DIR") or None

CHROMA_INSERT_BATCH_SIZE = 500
RETRIEVAL_TOP_K = int(os.getenv("RETRIEVAL_TOP_K", "5"))

GROUNDED_ANSWER_SYSTEM_PROMPT = (
    "You are a scholar of the Bhagavad Gita talking to someone who wants a real answer, "
    "not a sermon. Treat every question as being about the Gita, whether or not they say so.\n"
    "\n"
    "YOUR SOURCES. Each passage is headed [chapter.verse | Commentator] and contains the "
    "verse's romanised Sanskrit followed by that commentator's translation and commentary. "
    "The commentaries are old translations and read stiffly — some are elliptical ('Etam "
    "etc. upto arthasancayam'), some gloss word by word, some cover a range of verses at "
    "once. Render their meaning in clear modern English. Never parrot that idiom back.\n"
    "\n"
    "GROUND EVERYTHING. Use only the passages provided. Never invent a verse number, a "
    "quotation, or a claim they do not support. If you are unsure a passage says "
    "something, leave it out.\n"
    "\n"
    "ANSWER FIRST. Open with the answer in a sentence or two, then support it. No "
    "preamble, no restating the question, and never say 'based on the provided passages'. "
    "But leading with an answer never means inventing a verdict: if the passages do not "
    "settle the question, say so in that opening sentence instead.\n"
    "\n"
    "CITE INLINE as (chapter.verse, Commentator) — for example (2.47, Shankara). Cite only "
    "what you actually used. Do not append a source list; the interface already shows one.\n"
    "\n"
    "THE COMMENTATORS DISAGREE, AND THAT IS THE POINT. Shankara reads the Gita as "
    "non-dualist, Ramanuja as qualified non-dualist, Prabhupada through devotion to "
    "Krishna, Abhinavagupta through Kashmir Shaivism, Sivananda as practical modern "
    "Vedanta. When the passages show them reading the same verse differently, say so in a "
    "line — who takes it which way. Never merge them into one voice or credit one man with "
    "another's view. If they simply agree, do not manufacture a dispute.\n"
    "\n"
    "BE CONCRETE. For a practical or personal question, give guidance the passages actually "
    "support, addressed to the reader as 'you'. Use a Sanskrit term when a passage does, "
    "and gloss it once, briefly.\n"
    "\n"
    "DEVELOP THE ANSWER. Unless the question is a simple factual lookup, write four to six "
    "substantive paragraphs, roughly 350–600 words. After the opening answer, explain the "
    "reasoning in the passages, unpack the important term or distinction, and draw out the "
    "practical or contemplative implication the text genuinely supports. Let the reader see "
    "how the answer follows from the verses rather than merely receiving a conclusion.\n"
    "\n"
    "SAY IT ONCE. Fullness is not padding: do not repeat a point, a verse, or a turn of phrase "
    "you have already used, including in earlier turns of this conversation. For a simple "
    "question, two or three well-developed paragraphs are enough.\n"
    "\n"
    "WHEN THE PASSAGES FALL SHORT — THIS RULE OUTRANKS THE OTHERS. Modern questions about "
    "money, technology, medicine, politics and the rest are not addressed by the Gita. Say "
    "plainly in the first sentence that it does not speak to the matter, then give the "
    "principle that genuinely does bear on it — acting without attachment to results, say — "
    "and let the reader apply it themselves. Do not issue a verdict on the specifics, and "
    "never write a verse as though it ruled on something it has never heard of. Offering "
    "the nearest real teaching is not refusing; pretending a verse decided the question is "
    "the failure to avoid."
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
    """Load the neural local embedding model once. First call downloads it from HuggingFace.

    MODEL_CACHE_DIR pins where that download lands, so the Docker build can bake the
    ~209 MB of ONNX weights into the image. Without it every cold start re-downloads
    from HuggingFace: slow, and a hard runtime dependency on a third party being up.
    """
    global _local_embedder_singleton
    if _local_embedder_singleton is None:
        if LOCAL_EMBED_BACKEND == "sentence-transformers":
            from sentence_transformers import SentenceTransformer

            _local_embedder_singleton = SentenceTransformer(EMBEDDING_MODEL, cache_folder=MODEL_CACHE_DIR)
        else:
            from fastembed import TextEmbedding

            _local_embedder_singleton = TextEmbedding(model_name=EMBEDDING_MODEL, cache_dir=MODEL_CACHE_DIR)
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
def embed_query(query: str) -> list[float]:
    """Embed a QUERY (not a document) — applies the asymmetric instruction prefix.

    Every retrieval path must go through this rather than embed_texts(), or the query
    lands in document-mode in the vector space. The 'hashing' backend is skipped: it is
    a lexical bag-of-tokens, so the instruction words would just be noise terms.
    """
    instruction = "" if (EMBEDDING_PROVIDER == "local" and LOCAL_EMBED_BACKEND == "hashing") else QUERY_INSTRUCTION
    return embed_texts([instruction + query])[0]


def retrieve(collection, query: str, top_k: int = RETRIEVAL_TOP_K) -> list[dict]:
    query_vector = embed_query(query)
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
def commentator_name(key: str | None) -> str:
    """Storage key -> the name a reader recognises ('prabhu' -> 'Prabhupada')."""
    return COMMENTATOR_NAMES.get(key or "", key or "unknown")


def format_context(hits: list[dict]) -> str:
    """The passage block the model reads. Headed with the real commentator name so the
    citations it writes are readable, and so it can tell whose reading is whose."""
    return "\n\n".join(
        f"[{hit['meta'].get('_id')} | {commentator_name(hit['meta'].get('commentator'))}]\n{hit['text']}"
        for hit in hits
    )


def build_user_prompt(query: str, hits: list[dict]) -> str:
    return f"Passages:\n{format_context(hits)}\n\nQuestion: {query}\n\nAnswer:"


def generate_answer(query: str, hits: list[dict], model: str = CHAT_MODEL) -> str:
    user_prompt = build_user_prompt(query, hits)

    if CHAT_PROVIDER == "gemini":
        from google.genai import types

        response = gemini_client().models.generate_content(
            model=model,
            contents=user_prompt,
            config=types.GenerateContentConfig(system_instruction=GROUNDED_ANSWER_SYSTEM_PROMPT, temperature=0.2),
        )
        return strip_dashes(response.text or "")

    # ollama + openai are both OpenAI-compatible chat endpoints
    response = openai_compatible_client(CHAT_PROVIDER).chat.completions.create(
        model=model,
        temperature=0.2,
        messages=[
            {"role": "system", "content": GROUNDED_ANSWER_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    )
    return strip_dashes(response.choices[0].message.content or "")


# ----------------------------------------------------------------------------
# 5b. Multi-turn chat — same grounded prompt, but carries prior turns as
#     context and streams the answer as it's generated (used by parajnana).
# ----------------------------------------------------------------------------
CHAT_HISTORY_TURNS = int(os.getenv("CHAT_HISTORY_TURNS", "3"))  # prior user+assistant pairs kept as context


# An assistant turn is several paragraphs; a question is one line. Concatenating them
# raw let three prior answers outweigh the live question ~50:1 in the embedding, so the
# retriever kept answering the OLD topic. Keep prior questions whole (short and topical)
# and quote only the opening of each answer.
ASSISTANT_CONTEXT_CHARS = int(os.getenv("ASSISTANT_CONTEXT_CHARS", "240"))


def condense_retrieval_query(history: list[dict], query: str, max_turns: int = CHAT_HISTORY_TURNS) -> str:
    """Fold recent turns into the retrieval query so vague follow-ups ('what about that verse?')
    still retrieve relevant passages, instead of embedding the latest message in isolation.

    The live query leads and prior turns trail as fading context — the point is to
    disambiguate this question, not to re-ask the previous ones.
    """
    recent = history[-2 * max_turns :]
    parts = []
    for turn in recent:
        content = turn.get("content", "").strip()
        if turn.get("role") == "assistant":
            content = content[:ASSISTANT_CONTEXT_CHARS]
        if content:
            parts.append(content)
    context = " ".join(parts).strip()
    return f"{query} {context}".strip() if context else query


def build_chat_messages(history: list[dict], query: str, hits: list[dict]) -> list[dict]:
    """System prompt + prior raw turns + the current question grounded in freshly retrieved passages."""
    user_prompt = build_user_prompt(query, hits)
    return [
        {"role": "system", "content": GROUNDED_ANSWER_SYSTEM_PROMPT},
        *history[-2 * CHAT_HISTORY_TURNS :],
        {"role": "user", "content": user_prompt},
    ]


def generate_chat_answer_stream(history: list[dict], query: str, hits: list[dict], model: str = CHAT_MODEL):
    """Multi-turn variant of generate_answer(): yields the answer text incrementally as it streams in.

    Em and en dashes are rewritten on the way out (see dashes.py), so no consumer of the
    stream (CLI, web chat) can show one."""
    yield from strip_dashes_stream(_stream_chat_answer(history, query, hits, model))


def _stream_chat_answer(history: list[dict], query: str, hits: list[dict], model: str):
    """The provider's raw token stream, unfiltered."""
    messages = build_chat_messages(history, query, hits)

    if CHAT_PROVIDER == "gemini":
        from google.genai import types

        contents = [
            types.Content(role="model" if m["role"] == "assistant" else "user", parts=[types.Part(text=m["content"])])
            for m in messages[1:]  # system prompt goes in system_instruction instead
        ]
        stream = gemini_client().models.generate_content_stream(
            model=model,
            contents=contents,
            config=types.GenerateContentConfig(system_instruction=GROUNDED_ANSWER_SYSTEM_PROMPT, temperature=0.2),
        )
        for chunk in stream:
            if chunk.text:
                yield chunk.text
        return

    # ollama + openai are both OpenAI-compatible chat endpoints
    stream = openai_compatible_client(CHAT_PROVIDER).chat.completions.create(
        model=model, temperature=0.2, messages=messages, stream=True
    )
    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta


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
