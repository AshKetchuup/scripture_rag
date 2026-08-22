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

Two configuration decisions are load-bearing and were each paid for in debugging:

.env vs the machine environment. Locally .env must win: without override=True a stale
machine-level variable silently shadows it, which is how a revoked GEMINI_API_KEY in the
Windows user environment masked the working key. In a deployment the opposite must hold,
because the platform injects real env vars and no .env ships, so overriding would let a
stray file beat injected config. APP_ENV=production (set in the Dockerfile) flips it.

EMBEDDING_BATCH_SIZE. A local batch of 256 peaks at ~8 GB RSS, because attention is
quadratic in the padded batch length, and that OOM-kills small CI runners. 32 peaks at
~2.3 GB and is no slower, so CI overrides it explicitly.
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

IS_PRODUCTION = os.getenv("APP_ENV", "").lower() in ("prod", "production")
load_dotenv(override=not IS_PRODUCTION)


def env_int(name: str, default: int) -> int:
    """Integer from the environment, treating unset and blank alike as absent."""
    raw = os.getenv(name, "").strip()
    return int(raw) if raw else default


def env_optional_int(name: str) -> int | None:
    raw = os.getenv(name, "").strip()
    return int(raw) if raw else None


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

COMMENTATOR_NAMES = {
    "sankar": "Shankara",
    "raman": "Ramanuja",
    "prabhu": "Prabhupada",
    "abhinav": "Abhinavagupta",
    "siva": "Sivananda",
}
DOCUMENT_METADATA_FIELDS = ["_id", "chapter", "verse"]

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


def default_query_instruction(model: str) -> str:
    """The query-side instruction prefix a model family expects, or "" if none.

    bge-*-v1.5 is trained ASYMMETRICALLY: the QUERY carries an instruction prefix and the
    document carries none. Embedding both the same way puts the query in document mode and
    measurably costs recall — on the 40-question golden set, dense recall@5 went 0.2875 to
    0.3833 from adding the prefix alone. Documents stay un-prefixed, so enabling it needs
    no re-index.

    Only bge is auto-enabled, because other families prefix the DOCUMENT too and switching
    them on would silently invalidate an existing index: e5 uses "query: "/"passage: " and
    nomic uses "search_query: "/"search_document: ". Set QUERY_INSTRUCTION explicitly to
    opt in for those, and re-index with the matching document prefix when you do.
    """
    return "Represent this sentence for searching relevant passages: " if "bge" in model.lower() else ""


QUERY_INSTRUCTION = os.getenv("QUERY_INSTRUCTION", default_query_instruction(EMBEDDING_MODEL))
EMBEDDING_DIMENSIONS: int | None = env_optional_int("EMBEDDING_DIMENSIONS")

EMBEDDING_BATCH_SIZE_BY_PROVIDER = {"local": 256, "ollama": 64, "openai": 100}
EMBEDDING_BATCH_SIZE = env_int(
    "EMBEDDING_BATCH_SIZE", EMBEDDING_BATCH_SIZE_BY_PROVIDER.get(EMBEDDING_PROVIDER, 128)
)

MAX_EMBED_CHARS_BY_PROVIDER = {"local": 20000, "ollama": 8000, "openai": 24000}
MAX_EMBED_CHARS = MAX_EMBED_CHARS_BY_PROVIDER.get(EMBEDDING_PROVIDER, 20000)

HASHING_DIM = env_int("HASHING_DIM", 1024)
MODEL_CACHE_DIR = os.getenv("MODEL_CACHE_DIR") or None

CHROMA_INSERT_BATCH_SIZE = 500
RETRIEVAL_TOP_K = env_int("RETRIEVAL_TOP_K", 5)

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


def openai_compatible_client(provider: str):
    """OpenAI SDK client pointed at the right endpoint: OpenAI cloud or local Ollama.

    Clients and models are all constructed lazily, so importing this module needs no API
    keys and triggers no model download. Ollama needs no real key, only its
    OpenAI-compatible base URL.
    """
    from openai import OpenAI

    if provider == "ollama":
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


def field_value_to_text(value) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return "\n".join(str(inner_value) for inner_value in value.values())
    return json.dumps(value)


def load_documents() -> list[Document]:
    """One Document per (verse, commentator): the chunking unit the whole pipeline uses.

    Ids are deterministic ("BG2.47::raman"), which is what lets an interrupted index
    resume and what lets the BM25 and dense legs agree on the same chunk.
    """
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


def is_retryable_error(exc: Exception) -> bool:
    """True for rate-limit errors, which are worth backing off and retrying."""
    try:
        from google.genai.errors import ClientError

        if isinstance(exc, ClientError) and exc.code == 429:
            return True
    except ImportError:
        pass
    return "rate limit" in str(exc).lower() or "429" in str(exc)


def hash_embed(texts: list[str]) -> list[list[float]]:
    """Offline lexical embedding: L2-normalized hashed token counts. No downloads.

    Selected by LOCAL_EMBED_BACKEND=hashing so the pipeline runs in a firewalled
    environment that cannot reach HuggingFace. Crude next to a neural model, but a real
    keyword baseline rather than a stub.
    """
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
    """Embed texts as DOCUMENTS. Queries must go through embed_query() instead.

    Texts are truncated to MAX_EMBED_CHARS so hosted providers never exceed their input
    token limit (OpenAI 8191 tokens; Ollama embedding models often 2-8k). Local models
    truncate internally, so the cap is only a safeguard there.
    """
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
        supports_dimensions = EMBEDDING_DIMENSIONS and EMBEDDING_PROVIDER == "openai"
        kwargs = {"dimensions": EMBEDDING_DIMENSIONS} if supports_dimensions else {}
        response = openai_compatible_client(EMBEDDING_PROVIDER).embeddings.create(model=model, input=texts, **kwargs)
        return [item.embedding for item in response.data]

    raise ValueError(f"EMBEDDING_PROVIDER='{EMBEDDING_PROVIDER}' unsupported. Use 'local', 'ollama', or 'openai'.")


def get_chroma_collection():
    client = chromadb.PersistentClient(path=str(CHROMA_PERSIST_DIR))
    return client.get_or_create_collection(name=CHROMA_COLLECTION_NAME, metadata={"hnsw:space": "cosine"})


def index_documents(collection, documents: list[Document]) -> None:
    """Embed and store any chunks the collection is missing; verify it ends complete.

    Completeness is measured against len(documents), never against zero. Treating any
    "count > 0" as done counted a HALF-BUILT index as finished: an interrupted build then
    served a short index silently (the partial-index-2688 row in eval/results.csv scored
    recall@5 0.2271 against 0.2875 for the full 3576), and since the Dockerfile runs
    scripts/build_index.py at build time, that degraded index was baked into the image.
    So a partial index resumes, and a build that still ends short raises.

    Resuming matches on doc_id, which deliberately does NOT rescue a changed embedding
    model: those vectors have different dimensions and mixing them is worse than
    rebuilding. Delete data/processed/chroma when switching models.
    """
    expected = len(documents)
    stored = collection.count()
    if stored == expected:
        print(f"[index] Chroma already has all {stored} chunks — skipping embed/store.")
        return

    if stored:
        existing_ids = set(collection.get(include=[])["ids"])
        documents = [document for document in documents if document.doc_id not in existing_ids]
        print(f"[index] Chroma has {stored}/{expected} chunks — resuming the {len(documents)} missing.")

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

    final = collection.count()
    if final != expected:
        raise RuntimeError(
            f"Index incomplete: {final}/{expected} chunks in {CHROMA_PERSIST_DIR}. "
            "Re-run to resume; do not ship or measure against a partial index."
        )
    print(f"[index] Stored {final} chunks in {CHROMA_PERSIST_DIR}")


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


GENERATION_TEMPERATURE = 0.2


def commentator_name(key: str | None) -> str:
    """Storage key -> the name a reader recognises ('prabhu' -> 'Prabhupada').

    The corpus stores truncated keys. Citing "(18.58, prabhu)" at a reader is meaningless,
    and the model cannot reliably expand them on its own ("sankar" is not Sankara the
    demon-king), so they are resolved here and the model is handed the real names. The
    names are unaccented on purpose: they reach a Windows cp1252 console via ask.py.
    """
    return COMMENTATOR_NAMES.get(key or "", key or "unknown")


def format_context(hits: list[dict]) -> str:
    """The passage block the model reads.

    Headed with the real commentator name so the citations it writes are readable, and so
    it can tell whose reading is whose.
    """
    return "\n\n".join(
        f"[{hit['meta'].get('_id')} | {commentator_name(hit['meta'].get('commentator'))}]\n{hit['text']}"
        for hit in hits
    )


def build_user_prompt(query: str, hits: list[dict]) -> str:
    return f"Passages:\n{format_context(hits)}\n\nQuestion: {query}\n\nAnswer:"


def gemini_generation_config():
    """Gemini puts the system prompt in config, not in the message list."""
    from google.genai import types

    return types.GenerateContentConfig(
        system_instruction=GROUNDED_ANSWER_SYSTEM_PROMPT, temperature=GENERATION_TEMPERATURE
    )


def to_gemini_contents(messages: list[dict]):
    """Chat messages -> Gemini `contents`, dropping the system turn and renaming roles.

    Gemini calls the assistant role "model" and takes the system prompt separately, so the
    leading system message is excluded here and supplied via gemini_generation_config().
    """
    from google.genai import types

    return [
        types.Content(
            role="model" if message["role"] == "assistant" else "user",
            parts=[types.Part(text=message["content"])],
        )
        for message in messages
        if message["role"] != "system"
    ]


def generate_answer(query: str, hits: list[dict], model: str = CHAT_MODEL) -> str:
    """Single-turn grounded answer. Ollama and OpenAI share an OpenAI-compatible endpoint."""
    user_prompt = build_user_prompt(query, hits)

    if CHAT_PROVIDER == "gemini":
        response = gemini_client().models.generate_content(
            model=model, contents=user_prompt, config=gemini_generation_config()
        )
        return response.text

    response = openai_compatible_client(CHAT_PROVIDER).chat.completions.create(
        model=model,
        temperature=GENERATION_TEMPERATURE,
        messages=[
            {"role": "system", "content": GROUNDED_ANSWER_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    )
    return response.choices[0].message.content


CHAT_HISTORY_TURNS = env_int("CHAT_HISTORY_TURNS", 3)
ASSISTANT_CONTEXT_CHARS = env_int("ASSISTANT_CONTEXT_CHARS", 240)


def condense_retrieval_query(history: list[dict], query: str, max_turns: int = CHAT_HISTORY_TURNS) -> str:
    """Fold recent turns into the retrieval query so vague follow-ups ('what about that
    verse?') still retrieve relevant passages, instead of embedding the latest message alone.

    The live query leads and prior turns trail as fading context — the point is to
    disambiguate this question, not to re-ask the previous ones.

    Assistant turns are truncated to ASSISTANT_CONTEXT_CHARS because an answer is several
    paragraphs while a question is one line. Concatenated raw, three prior answers
    outweighed the live question roughly 50:1 in the embedding and the retriever kept
    answering the OLD topic. Prior questions stay whole, being short and topical.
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
    """Multi-turn variant of generate_answer(): yields the answer text as it streams in."""
    messages = build_chat_messages(history, query, hits)

    if CHAT_PROVIDER == "gemini":
        stream = gemini_client().models.generate_content_stream(
            model=model, contents=to_gemini_contents(messages), config=gemini_generation_config()
        )
        for chunk in stream:
            if chunk.text:
                yield chunk.text
        return

    stream = openai_compatible_client(CHAT_PROVIDER).chat.completions.create(
        model=model, temperature=GENERATION_TEMPERATURE, messages=messages, stream=True
    )
    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta


def require_generation_key() -> None:
    """Fail fast with an actionable message when the configured provider needs a key.

    Ollama is local and needs none.
    """
    if CHAT_PROVIDER == "ollama":
        return
    if CHAT_PROVIDER == "gemini":
        if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
            raise RuntimeError("GEMINI_API_KEY not set (needed for generation). Add it to .env.")
    elif not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY not set (needed for generation). Add it to .env.")


DEMO_QUESTION = "As a student how can I learn subjects quickly, how do I concentrate"
RULE_WIDTH = 72


def main() -> None:
    """Build the index if needed, then demonstrate one end-to-end question.

    CI runs this as the index build step, so generation must never be required to succeed:
    a missing key or an unreachable Ollama is reported and skipped, leaving the retrieved
    sources as the useful output.
    """
    documents = load_documents()
    print(f"[load] {len(documents)} chunks (verse × commentator)")

    collection = get_chroma_collection()
    index_documents(collection, documents)

    hits = retrieve(collection, DEMO_QUESTION)
    print("\n--- retrieved sources ---")
    for hit in hits:
        metadata = hit["meta"]
        print(f"  {metadata.get('_id')} · {str(metadata.get('commentator')):8} (dist {hit['distance']:.3f})")

    print("\n" + "=" * RULE_WIDTH)
    print("Q:", DEMO_QUESTION)
    print("=" * RULE_WIDTH)
    try:
        require_generation_key()
        print(generate_answer(DEMO_QUESTION, hits))
    except Exception as exc:
        print(f"[generation skipped — {type(exc).__name__}: {str(exc)[:160]}]")
        print(
            "Retrieval works. For generation: run Ollama (`ollama serve` + "
            "`ollama pull llama3.1`), or set a cloud provider."
        )


if __name__ == "__main__":
    main()
