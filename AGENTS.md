# AGENTS.md — scripture-rag

Personal project (NOT FundApps work). A retrieval-augmented chatbot over the
Bhagavad Gita. Part of a larger 3-month AI-engineering plan (Notion roadmap link
at the bottom). This file is the handoff context for any fresh session.

## Status
**Week 1 (baseline RAG) DONE:** load → chunk → embed (local) → Chroma → retrieve →
generate. Runnable via CLI, FastAPI, and Streamlit.
**Week 2 (eval harness) DONE:** `recall@k` + `MRR` hand-written in `eval/metrics.py`;
`eval/run.py` → `results.csv`. Baseline dense recall@5 0.2875 / MRR 0.3102 (40 Qs).
**Week 3 (hybrid) DONE:** BM25 + RRF + metadata filters → recall@5 0.3604 / MRR 0.3509.
**Current best (k=5, 40 Qs):** dense **0.3833** / 0.3359 · hybrid **0.3854** / 0.3679,
after adding bge's asymmetric query prefix (`embed_query`) and diacritic folding in
`tokenize()`. Note dense+prefix ≈ hybrid+prefix on OVERALL recall — most of the original
BM25 gain was compensating for the missing query prefix. BM25 still owns `verse-ref` and
`sanskrit-term`, so keep it, but re-check `leg_attribution` before claiming hybrid's value.
**Deployed:** Dockerised FastAPI + baked Chroma index → Cloud Run / Railway; Next.js
front end in `web/`; streaming chat via `app/chat.py`. CI (`.github/workflows/ci.yml`)
runs the retrieval eval on every push and **fails the build** below
`--min-recall 0.34 --min-mrr 0.32` (`scripts/eval_gate.py`). Retrieval eval needs no
LLM, so the gate is fast, free and deterministic.

**Next: implement the Week-3 hybrid diagnostic stubs** in `eval/metrics.py`
(`first_hit_rank`, `leg_attribution`, `filter_outcome`) — plumbing + specs are ready,
their `results.csv` columns are blank until then (the runner prints which are missing).
Then Week 4 = graph retrieval (`src/graph_retrieval.py` is all stubs, `CONCEPT_LEXICON`
is an empty dict). Per `docs/GRAPH_RETRIEVAL.md` sequencing, the multi-value commentator
filter and concept lexicon come BEFORE the graph.

**Graph retrieval (Week 4) lecture + plan → `docs/GRAPH_RETRIEVAL.md`.** Measured
finding: comparison questions fail because `parse_query_filters` returns a SINGLE
`commentator` and `$eq`-filters the other side out of the pool ("Shankara vs Ramanuja on
2.47" → 1 hit, raman only). A graph will NOT fix that. Sanskrit misses are mostly
diacritics (`sthitaprajña` vs `sthitaprajna`; 3576/3576 chunks affected). Fix the filter
and tokenizer first; the graph's real value is CITES edges + concept bridging.

**Speed / quality / deploy / LLMOps plan → `docs/ROADMAP.md`** (measured baseline,
phased). Headline: this laptop has **no GPU**, so CPU generation is a dead end;
retrieval is 0.24s and generation is ~99% of latency. Do NOT fine-tune the LLM — at
recall@5 = 0.36 the right verse is missing from context 64% of the time, and no
fine-tune fixes absent context. Reranker first, then embedding fine-tune.

## Architecture
- **Corpus:** `data/raw/*.json` — 719 Gita verses (vedicscriptures format, ~20
  commentators each). We use the **5 English commentaries**: `raman, sankar,
  prabhu, abhinav, siva`.
- **Chunking:** one Document per `(verse, commentator)`; id `"BG2.47::raman"`;
  metadata = `source, commentator, _id, chapter, verse`.
- **Embeddings:** LOCAL (no API). fastembed + `BAAI/bge-base-en-v1.5` default.
  `LOCAL_EMBED_BACKEND` = `fastembed` | `sentence-transformers` | `hashing`.
- **Store:** Chroma (persistent, `data/processed/chroma`, cosine). **49MB** — small
  enough to bake into a deploy image; it is not a performance problem.
- **Generation:** **Gemini** (`LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-flash-lite-latest`)
  — measured 1.76s vs 27.6s for the fastest local model on this GPU-less laptop.
  Use a **non-reasoning** model: Gemini 3.x flash burns 400–600 thinking tokens on a task
  that needs none (10–44s). Ollama still works offline; the eval harness needs no LLM.
  `load_dotenv(override=True)` — `.env` beats machine env vars, because a stale OS-level
  `GEMINI_API_KEY` silently shadowed the working one. Ship no `.env` when deploying.

## Files
- `src/embeddings.py` — pipeline core (load, chunk, embed, index, dense retrieve, generate)
- `src/retrieval.py` — hybrid retrieval: BM25, RRF, filter parsing/inheritance, `retrieve()`
  dispatcher (`RETRIEVAL_METHOD` = `hybrid` | `dense` | `graph`)
- `src/graph_retrieval.py`, `src/build_graph.py` — **all stubs** (Week 4)
- `eval/` — `golden.jsonl` (40 Qs, field is `category`), `metrics.py` (3 stubs left),
  `run.py`, `results.csv` + `by_category.csv` (join on `run_id`), `runs/` per-question detail
- `app/api.py` FastAPI (`/ask`, `/health`) · `app/chat.py` streaming · `app/ratelimit.py`
  · `app/ui.py` Streamlit · `scripts/ask.py` CLI · `scripts/parajnana.py` rich REPL
- `scripts/build_index.py` — index build used by `docker build`; `scripts/eval_gate.py` — CI gate
- `web/` — Next.js front end · `Dockerfile`, `cloudbuild.yaml`, `railway.json`, `DEPLOY.md`
- `docs/ROADMAP.md` (speed/quality/deploy/LLMOps) · `docs/GRAPH_RETRIEVAL.md` (Week 4 spec)
- `README.md` — run steps · `.env.example` — config template

## Environment gotchas (IMPORTANT)
- **This FundApps devcontainer FIREWALLS HuggingFace + all LLM APIs** (Gemini/OpenAI).
  Neural embeddings + generation CANNOT run here. To run offline in-container, set
  `LOCAL_EMBED_BACKEND=hashing` (crude lexical, no download). **Real quality
  (bge + Ollama) runs on a personal laptop — fully local, no keys.**
- The container **wipes `.venv`** on reset. Rebuild: `uv venv --clear && uv pip install -r requirements.txt`
- Switching embedding model changes vector dims → `rm -rf data/processed/chroma` before re-running.
- **Working on the Windows/OneDrive checkout (`/mnt/c/...`, a `v9fs` mount):** Windows
  tooling once rewrote every tracked file to CRLF, producing a phantom 605-insertion /
  605-deletion diff on ~778 files that was byte-identical after stripping CR. `.gitattributes`
  now pins `* text=auto eol=lf`, so don't "fix" it by changing `core.autocrlf`. Diagnose with
  `git ls-files --eol` (want `i/lf w/lf`) and `git diff --ignore-cr-at-eol --exit-code`.
  On this mount `git status` also reports stale ` M` entries that `git diff` does not —
  `git diff` and `git ls-files -s` vs `git hash-object` are authoritative; `git add -A`
  refreshes the index and clears the noise. Both venvs self-ignore (uv writes `.gitignore`
  with `*`), so `.venv-win` (544MB) is never a commit risk.
- **A partial Chroma index no longer counts as complete.** `index_documents()` compares
  `collection.count()` to `len(documents)`, resumes only the missing ids, and RAISES if it
  ends short — previously any `count > 0` meant "done", so an interrupted build silently
  served a short index (`partial-index-2688`: recall@5 0.2271 vs 0.2875) and `docker build`
  baked it into the image.

## Working agreement (roadmap's "slop vs skill")
Owner writes the **brains by hand**: chunking design, retrieval logic, prompt, and
the eval metrics (recall@k, MRR). **Delegate the plumbing**: scaffolding, API/UI
boilerplate, ingestion glue, data munging. Do NOT write the metric functions for them
— that covers the Week-2 metrics AND the Week-3 hybrid diagnostics (`first_hit_rank`,
`leg_attribution`, `filter_outcome`). Leave specced docstring stubs raising
`NotImplementedError` and guide instead.

## Week 2 (eval harness) — done, kept for reference
- `eval/golden.jsonl`: `{id, question, expected_verse_ids, category}` (40 → 150; the field
  is `category`, not `theme`). Thin where it matters: `verse-ref` n=1, `commentator-filter`
  n=2, `sanskrit-term` n=4 — per-category means below ~10 are noise.
- `recall@k` + `MRR` by hand (dedupe to unique verse ids — 5 chunks/verse)
- runner → `eval/results.csv` with config labels → **baseline**
- Read: hamel.dev/blog · docs.ragas.io

## Roadmap
Notion "Roadmap: Skills, Not Slop": https://app.notion.com/p/d627f148cc65410e8c85928dcaa13ea2
