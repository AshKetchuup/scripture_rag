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
- An LLM API key for **generation** — Gemini (free tier) or OpenAI.
  (Embeddings are **local** — no key, no cost.)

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

LLM_PROVIDER=gemini
LLM_MODEL=gemini-2.0-flash
GEMINI_API_KEY=your_key_here
```

### 3. Run — three ways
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
- **OpenAI instead of Gemini:** set `EMBEDDING_PROVIDER=openai` / `LLM_PROVIDER=openai`
  and `OPENAI_API_KEY=...`.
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
