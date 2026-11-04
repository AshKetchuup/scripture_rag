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
**Current best (k=5, 40 Qs, golden set v2):** dense **0.3979** / 0.3873 ·
hybrid **0.4417** / 0.4396 (v1: dense 0.3833 / 0.3359 · hybrid 0.3854 / 0.3679).
The v1→v2 jump is a RE-LABELLING, not a retrieval change: v2 adds neighbouring verses
of the same passage (2.48/2.49 alongside 2.47, etc.) to `expected_verse_ids`, so only
compare rows within one golden-set version. Rationale + its selection bias →
`eval/README.md`. Retrieval itself is unchanged since bge's asymmetric query prefix
(`embed_query`) and diacritic folding in `tokenize()`.
Note dense+prefix ≈ hybrid+prefix on OVERALL recall — most of the original
BM25 gain was compensating for the missing query prefix. BM25 still owns `verse-ref` and
`sanskrit-term`, so keep it, but re-check `leg_attribution` before claiming hybrid's value.
**Next: implement the Week-3 hybrid diagnostic stubs** in `eval/metrics.py`
(`first_hit_rank`, `leg_attribution`, `filter_outcome`) — plumbing + specs are ready,
their `results.csv` columns are blank until then. Then Week 4 = graph retrieval
(`src/graph_retrieval.py` is all stubs).

**Graph retrieval (Week 4) lecture + plan → `docs/GRAPH_RETRIEVAL.md`.** Measured
finding: comparison questions fail because `parse_query_filters` returns a SINGLE
`commentator` and `$eq`-filters the other side out of the pool ("Shankara vs Ramanuja on
2.47" → 1 hit, raman only). A graph will NOT fix that. Sanskrit misses are mostly
diacritics (`sthitaprajña` vs `sthitaprajna`; 3576/3576 chunks affected). Fix the filter
and tokenizer first; the graph's real value is CITES edges + concept bridging.

**Web UI (`web/`, Next.js "Jnana") plan → `docs/UI_PLAN.md`.** Steps 1-2 built: Markdown
rendering, `src/dashes.py` dash filter + `tests/`, new copy, then the shell/composer layout
fixes (header, Stop, scroll-follow, contrast, dvh), then clickable citations + source cards
(`web/src/lib/citations.ts`, `Sources.tsx`, `Reply.tsx`; `npm test` in `web/`), with two settings:
sources below the answer (on) and citations in the text (off). Still plan: settings popover,
desktop sources rail, landing composer, graph slot. The system-prompt edits in it are
the owner's call and have NOT been made.

**Jnana bench (`bench/`, tau-bench-style evaluation) → `docs/JNANA_BENCH.md`.** A `jnana` domain in
tau2-bench's plug-in format (policy P1-P9, `search_passages` + `get_verse`, 74 tasks: the 40 golden questions + 34
authored failure-mode scripts, 13 of them held out for the final report), the product's own pipeline as the agent,
tau2's `llm_agent` as the generic baseline. 10 graders (3 code-only, 7 code + LLM judge) each fail with a cause
(`retrieval_miss` vs `generation_miss` is the useful split), plus pass^k / pass@k / bootstrap intervals / paired
before-after (`metrics.py`, `compare.py`), 46 hand-labelled judge-calibration cases, and an offline retrieval probe.
180 offline tests (mutation-checked) + 5 strict xfails that pin known retriever bugs. **Written by the assistant at the
owner's explicit request ("YOU are writing everything here"); the owner has not yet read the grader decisions listed in
the doc, so review them. This does NOT change the working agreement for `eval/metrics.py`: `first_hit_rank`,
`leg_attribution`, `filter_outcome` are still the owner's stubs.** No real model has run the bench yet: it needs
`GEMINI_API_KEY` (+ `ANTHROPIC_API_KEY` for a Claude judge) and `huggingface.co` allowed in a new cloud session (steps in
the doc). It is "tau-bench-style", never an official tau-bench score. Offline probe finding (real retriever, no model): all
four two-commentator comparison questions retrieve only the LAST-named commentator, and "the next verse" does not advance.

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
- `src/embeddings.py` — the whole pipeline (load, embed, index, retrieve, generate)
- `scripts/ask.py` — CLI · `app/api.py` — FastAPI (`/ask`, `/health`) · `app/ui.py` — Streamlit
- `README.md` — run steps · `.env.example` — config template

## Environment gotchas (IMPORTANT)
- **This FundApps devcontainer FIREWALLS HuggingFace + all LLM APIs** (Gemini/OpenAI).
  Neural embeddings + generation CANNOT run here. To run offline in-container, set
  `LOCAL_EMBED_BACKEND=hashing` (crude lexical, no download). **Real quality
  (bge + Ollama) runs on a personal laptop — fully local, no keys.**
- The container **wipes `.venv`** on reset. Rebuild: `uv venv --clear && uv pip install -r requirements.txt`
- Switching embedding model changes vector dims → `rm -rf data/processed/chroma` before re-running.

## Working agreement (roadmap's "slop vs skill")
Owner writes the **brains by hand**: chunking design, retrieval logic, prompt, and
the eval metrics (recall@k, MRR). **Delegate the plumbing**: scaffolding, API/UI
boilerplate, ingestion glue, data munging. Do NOT write the metric functions for them
— that covers the Week-2 metrics AND the Week-3 hybrid diagnostics (`first_hit_rank`,
`leg_attribution`, `filter_outcome`). Leave specced docstring stubs raising
`NotImplementedError` and guide instead.

## Week 2 (eval harness) — done, kept for reference
- `eval/golden.jsonl`: `{id, question, expected_verse_ids, theme}` (~40 → 150)
- `recall@k` + `MRR` by hand (dedupe to unique verse ids — 5 chunks/verse)
- runner → `eval/results.csv` with config labels → **baseline**
- Read: hamel.dev/blog · docs.ragas.io

## Roadmap
Notion "Roadmap: Skills, Not Slop": https://app.notion.com/p/d627f148cc65410e8c85928dcaa13ea2
