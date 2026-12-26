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
- A **Gemini API key** for generation. Embeddings, retrieval and the eval harness are
  fully local and need no key.

### 2. Setup
```bash
cd scripture-rag
uv venv && uv pip install -r requirements.txt     # or: python -m venv .venv && pip install -r requirements.txt
cp .env.example .env
```

Edit `.env`:
```env
LOCAL_EMBED_BACKEND=fastembed          # excellent local model, downloads from HuggingFace
EMBEDDING_MODEL=BAAI/bge-base-en-v1.5  # or bge-large-en-v1.5, mxbai-embed-large-v1

LLM_MODEL=gemini-flash-lite-latest     # non-reasoning model — fast, no thinking tokens
GEMINI_API_KEY=...
```

### 3. Run — three ways
```bash
# a) CLI
python src/embeddings.py                                  # runs a sample question
python scripts/ask.py "How should I act toward results?"  # ask your own

# b) API  (interactive docs at http://localhost:8000/docs)
uvicorn app.api:app --reload --port 8000

# c) Web app — the real front end (see below)
cd web && npm install && npm run dev

# d) Streamlit  (throwaway debug UI)
streamlit run app/ui.py
```

**First run** downloads the embedding model once (~a minute) and embeds all
~3,576 chunks into `data/processed/chroma`. Every run after is instant (the
index is reused).

---

## The web app (`web/`)

A Next.js + TypeScript front end: a six-stage path through the Gītā, and **Jñāna**,
a chat that streams grounded answers token by token and shows the passages each
answer rests on.

```bash
# terminal 1 — backend
uvicorn app.api:app --reload --port 8000

# terminal 2 — front end  ->  http://localhost:3000
cd web
npm install
npm run dev
```

Needs Node 18.18+ (20 LTS recommended). Nothing else to configure: the browser
talks to same-origin `/api/*`, which Next rewrites to `http://127.0.0.1:8000`.
Point it elsewhere with `BACKEND_URL` (see `web/.env.example`); if you instead
call the backend directly from the browser, add your origin to `CORS_ORIGINS`.

`/graph` shows how the Gita connects: the topics map, one idea across the five
commentators, and the verses they link to each other. It reads
`web/src/data/graph.json`, so it works without the backend. After changing
`src/concepts.json` or the graph code, run `python scripts/export_graph.py`; CI
fails if that file is out of date.

The first request builds the Chroma index, so the very first answer is slow and
every one after is not. Without a generation key you still get retrieval — the
chat shows the retrieved verses and reports the missing key inline.

### How the streaming works

`POST /chat/stream` takes the whole conversation and replies with Server-Sent
Events, sources first so citations render while the answer is still arriving:

```
event: sources   data: [{id, chapter, verse, commentator, distance, text, via}, ...]
event: token     data: {"text": "..."}
event: error     data: {"message": "..."}
event: done      data: {}
```

`via` is null, or says how the graph found the passage: a shared topic, or a
commentator's link from another verse.

`app/chat.py` is the web equivalent of `scripts/parajnana.py` — same conversational
retrieval (`retrieval.conversational_query` + `filter_context`, so "and what about
that verse in Ramanuja?" resolves against the previous turn) and the same
`embeddings.generate_chat_answer_stream` generator.

---

## Graph retrieval

Chat answers come from three searches fused together: embeddings, BM25 and a graph
of topics and verse links. The graph is built in memory when the API starts (about
3 seconds). Set `GRAPH_RETRIEVAL=0` to go back to embeddings and BM25 only, or
change `GRAPH_LEG_WEIGHT` (default 1.0). Design and results are in
`docs/GRAPH_RETRIEVAL.md`.

```bash
python src/build_graph.py --samples 50   # build it and print links to check by hand
```

## Notes
- **Switching embedding model** changes vector dimensions — delete the index
  first so it rebuilds: `rm -rf data/processed/chroma`.
- **Firewalled/offline environment** (no HuggingFace access): set
  `LOCAL_EMBED_BACKEND=hashing` — a dependency-free lexical embedding so the
  pipeline still runs (crude retrieval; use `fastembed` for real quality).
- **Any HuggingFace model:** `LOCAL_EMBED_BACKEND=sentence-transformers`
  (`pip install sentence-transformers`).

## Layout
```
src/embeddings.py   the pipeline (load, embed, index, retrieve, generate)
src/concepts.json   the topic list and the words that signal each topic
src/build_graph.py  builds the graph of verses, commentaries and topics
src/graph_retrieval.py  the graph search
scripts/ask.py      CLI
scripts/export_graph.py  writes the graph file the web page reads
app/api.py          FastAPI service (/ask, /health)
app/chat.py         SSE streaming chat endpoint (/chat/stream)
app/ui.py           Streamlit UI (debug only)
web/                Next.js + TypeScript front end (the path + Jñāna chat)
data/raw/           the Gita verse JSONs (source corpus)
data/processed/     Chroma index (generated; gitignored)
eval/               Week 2: golden set + metrics (to build next)
```
