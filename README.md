# Bhagavad Gita — RAG (Week 1 baseline)

A retrieval-augmented chatbot over the Bhagavad Gita: 5 English commentaries
(Ramanuja, Shankara, Prabhupada, Abhinavagupta, Sivananda), one chunk per
`(verse, commentator)`, embedded locally and stored in Chroma, with grounded,
citation-first answers.

**Pipeline:** load JSON verses → chunk per commentator → embed (local) → Chroma
→ retrieve top-k → generate a grounded answer with `(chapter.verse, commentator)`
citations.

---

## Run it on another laptop

### 1. Prerequisites
- Python 3.11+
- [`uv`](https://docs.astral.sh/uv/) (or plain `pip`)
- [**Ollama**](https://ollama.com) for local generation — no API key, no rate limits.
  Install it, then `ollama pull llama3.1`. Embeddings are local too → **fully offline stack**.

### 2. Setup
```bash
cd scripture-rag
uv venv && uv pip install -r requirements.txt     # or: python -m venv .venv && pip install -r requirements.txt
cp .env.example .env
```

Edit `.env`:
```env
EMBEDDING_PROVIDER=local
LOCAL_EMBED_BACKEND=fastembed          # excellent local model, downloads from HuggingFace
EMBEDDING_MODEL=BAAI/bge-base-en-v1.5  # or bge-large-en-v1.5, mxbai-embed-large-v1

LLM_PROVIDER=ollama                    # fully local generation — no key, no rate limits
LLM_MODEL=llama3.1                     # ollama pull llama3.1  (or qwen2.5, gemma2, mistral)
OLLAMA_BASE_URL=http://localhost:11434/v1
```

### 3. Run — three ways
> Make sure Ollama is running first (`ollama serve`, or just open the desktop app).
```bash
# a) CLI
python src/embeddings.py                                  # runs a sample question
python scripts/ask.py "How should I act toward results?"  # ask your own

# b) API  (interactive docs at http://localhost:8000/docs)
uvicorn app.api:app --reload --port 8000

# c) UI
streamlit run app/ui.py
```

**First run** downloads the embedding model once (~a minute) and embeds all
~3,576 chunks into `data/processed/chroma`. Every run after is instant (the
index is reused).

---

## Notes
- **Switching embedding model** changes vector dimensions — delete the index
  first so it rebuilds: `rm -rf data/processed/chroma`.
- **Cloud LLM instead of Ollama:** set `LLM_PROVIDER=openai` (+ `OPENAI_API_KEY`) or
  `LLM_PROVIDER=gemini` (+ `GEMINI_API_KEY`). Ollama is the default, so you need neither.
- **Firewalled/offline environment** (no HuggingFace access): set
  `LOCAL_EMBED_BACKEND=hashing` — a dependency-free lexical embedding so the
  pipeline still runs (crude retrieval; use `fastembed` for real quality).
- **Any HuggingFace model:** `LOCAL_EMBED_BACKEND=sentence-transformers`
  (`pip install sentence-transformers`).

## Layout
```
src/embeddings.py   the pipeline (load, embed, index, retrieve, generate)
scripts/ask.py      CLI
app/api.py          FastAPI service (/ask, /health)
app/ui.py           Streamlit UI
data/raw/           the Gita verse JSONs (source corpus)
data/processed/     Chroma index (generated; gitignored)
eval/               Week 2: golden set + metrics (to build next)
```
