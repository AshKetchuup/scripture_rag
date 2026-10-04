# Roadmap — speed, quality, deployment, LLMOps

Weeks 1–3 (baseline RAG → eval harness → hybrid retrieval) are done; see `AGENTS.md`
for status and `eval/README.md` for the harness. This file covers what comes next:
making it **fast**, making it **good**, and getting it **deployed and kept deployed**.

Written against measured numbers, not vibes. Re-measure before trusting any of it.

**For the ordering of the current work — reranker, graph, de-slop — read `docs/PLAN.md`
first.** This file is the surrounding context: latency, deployment and LLMOps. The three
active tracks have their own specs (`docs/RERANKER.md`, `docs/GRAPH_RETRIEVAL.md`,
`docs/CLEANUP.md`), and the reading list is `docs/RESOURCES.md`.

---

## Measured baseline

Hardware: **Intel i7-1260P, 16GB RAM, no discrete GPU.** That last fact drives most
of what follows.

| stage | time | note |
|---|---|---|
| import + bge load + BM25 build | 8.4s | **cold start, paid by every new process** |
| open Chroma | 0.23s | |
| query embed (warm) | 0.11s | |
| hybrid retrieve (warm) | 0.24s | |
| generation, `llama3.1:8b` | minutes | 4-model benchmark did not finish in 5 min |

Context sent to the LLM: **10,620 chars (~2,700 tokens)** for `top_k=5`.
Chroma on disk: **49MB**. Raw corpus: 37MB. 3,576 chunks over 719 verses.

**Retrieval is 0.24s. Generation is ~99% of latency.** Optimise accordingly.

---

## Three findings that redirect the obvious plan

### 1. Do not fine-tune the LLM yet
`recall@5 = 0.44` (golden v2) — the correct verse is **absent from the context ~56% of
the time**.
Fine-tuning adjusts style, format and tone. It cannot make a model cite a verse it was
never shown. Fine-tuning now would burn weeks and barely move the eval. Fix retrieval
first. (Secondary: 40 golden examples is ~2 orders of magnitude short of an SFT set.)

### 2. The vector store is not the bottleneck
49MB. Moving it to a managed vector DB saves 49MB of disk and 0.24s of latency, while
adding a network hop, a service to operate, and a new failure mode. The premise that
"these Chroma embeddings are slowing down my machine" is not supported by measurement.

### 3. The corpus is static
719 verses that will never change. This makes the deployment answer unusual and easy —
see Phase 3. Most vector-DB advice assumes a corpus that grows; yours doesn't.

---

## Phase 0 — ~~Verify silent context truncation~~ (moot; one part survives)

The original worry: Ollama's default `num_ctx` is **2048 tokens** and we send ~2,700, so
Ollama would have been **silently discarding the earliest retrieved passages**.

**This no longer applies.** Generation runs on Gemini, whose context window is orders of
magnitude larger than anything this pipeline sends, and the Ollama path is being deleted
(`docs/CLEANUP.md`). It is recorded here because the *class* of bug is worth remembering:
a correctness failure dressed as a performance problem, invisible in every metric.

What survives, and moves into Phase 1.2: **log the rendered prompt's token count per
turn, and make exceeding any configured limit loud.** Never truncate silently. That is
also the measurement you need before capping chunk size.

---

## Phase 1 — Latency

**Decision: generation moves to a managed API; embeddings stay local.**
CPU generation on this hardware is a dead end — an 8B model with a 2.7k-token prompt is
minutes per answer, and no amount of tuning fixes the absence of a GPU. Embeddings stay
local because they measurably are not a problem (0.11s warm) and keep the ingest path
key-free and offline.

This weakens the "fully local, no keys" claim in `AGENTS.md`. That's a deliberate
trade: a demo nobody will wait for has no value. Embeddings, indexing and the entire
eval harness still need no key and no network, so all retrieval work stays fully local —
only *generation* now requires an API. Ollama was kept as an offline fallback for a
while; item 6 below retires it.

Ordered by expected ROI:

1. **DONE — generation routed to Gemini.** `LLM_PROVIDER=gemini`,
   `LLM_MODEL=gemini-flash-lite-latest`. Measured on the real prompt (8,184 input tokens):

   | model | latency |
   |---|---|
   | **`gemini-flash-lite-latest`** | **1.76s** |
   | `gemini-3.6-flash` (`thinking_level=low`) | 10.87s |
   | `gemini-3.6-flash` (default) | 12–17s |
   | `gemini-3.5-flash` | 43.9s |
   | local `qwen2.5:0.5b` (smaller 3.1k prompt!) | 27.6s |
   | local `qwen2.5:1.5b` (smaller 3.1k prompt!) | 36.4s |

   **Pick a non-reasoning model.** Gemini 3.x "flash" models spend 400–600 *thinking*
   tokens before answering. Grounded citation-from-context needs no reasoning — the
   answer is in the prompt — so that budget is pure latency. `thinking_budget=0` is
   rejected on 3.x; `thinking_level=low` still costs 10.9s. Answer quality from
   flash-lite was indistinguishable (arguably better grounded) on the 18.66 test.

   Gotcha fixed: a stale machine-level `GEMINI_API_KEY` silently shadowed `.env`
   because `load_dotenv()` defaults to `override=False`. Now `override=True` — see the
   comment in `src/embeddings.py`. **When deploying, ship no `.env` and use real env vars.**
2. **Cut context tokens — chunking has NO size cap.** Measured: the single Shankara
   chunk for BG18.66 is **35,521 chars → 8,184 tokens on its own**. One chunk can fill
   the whole window, starving the other retrieved passages and multiplying cost per
   call. `load_documents()` concatenates `et` + `ec` with no maximum. Add a per-chunk
   cap (and consider splitting long commentaries into sub-chunks that keep the same
   `_id`, so verse-level metrics are unaffected). Then let the Phase 2 reranker take
   `top_k` 5 → 3.
3. **Cache the BM25 index to disk.** `get_bm25_index` re-reads and re-tokenises 3,576
   documents on every cold start (1.4s). Pickle it, keyed on the collection signature
   already computed in `src/retrieval.py`.
4. **Preload bge at process start**, don't lazily load on first query (3.5s).
5. **Stream everywhere.** `parajnana` streams; `app/api.py` and `app/ui.py` do not.
   Doesn't reduce latency — transforms perceived latency.
6. ~~**Keep the local path viable.**~~ **Reversed — the local path is being deleted.**
   CPU generation was measured at 27.6s against Gemini's 1.76s, so the Ollama branch has
   been dead code since generation moved. Removing it is step 0 of `docs/PLAN.md`; the
   inventory is in `docs/CLEANUP.md`. The table above stays as the evidence for the
   decision. Embeddings and the whole eval harness remain local and key-free.

**Acceptance:** p50 end-to-end < 3s warm on the managed path; cold start < 2s;
recall@5 unchanged (retrieval untouched by all of this).

---

## Phase 2 — Quality, in payback order

### 2a. Cross-encoder reranker — do this first
**Full spec: `docs/RERANKER.md`. Stubs: `src/rerank.py`.**

Retrieve ~50 → fuse → rerank the top 30 with a cross-encoder → keep 3–5. **No training
required, no re-index.** Typically the largest single recall@5 gain available at this
stage, and it *shrinks* the context, so it pays into Phase 1 as well.

Two things the spec adds that are specific to this corpus: start with
`Xenova/ms-marco-MiniLM-L-6-v2` (0.08 GB, ONNX via the `fastembed` you already depend on)
rather than `bge-reranker-base` (1.04 GB) on a GPU-less laptop; and note that a
cross-encoder truncates at 512 tokens while **11.6% of chunks exceed that** (max 35,403
chars), so what the reranker scores and what the LLM reads must be different strings.

**Acceptance:** a new `results.csv` row; recall@5 materially above the **0.4417** hybrid
baseline (golden v2). If it isn't, say so in the label and keep the negative result.

### 2b. Fine-tune the *embedding* model, not the LLM
`bge-base` on (question → verse) pairs, MultipleNegativesRankingLoss. This attacks
recall@5 directly, which is the actual bottleneck.

- Generate ~2–3k synthetic questions per verse with an LLM; hand-verify a sample.
- **Hold out the 40 golden questions as an untouched test set.** Training on them makes
  every number afterwards a lie.
- Changing the embedding model changes vector dims → rebuild the index (see `AGENTS.md`).

### 2c. LLM fine-tuning — last, and gated
Only when: `recall@5 > 0.8` **and** the residual errors are demonstrably *format*
errors, not missing-context errors. Then QLoRA on a 1–3B model for citation-format
adherence, on rented GPU (Colab/Modal).

Prerequisite you don't have yet: a **generation** metric (faithfulness, citation
accuracy). Everything in `eval/` today measures retrieval only. Build that first or you
cannot tell whether the fine-tune helped.

---

## Phase 3 — Deployment

### Where the embeddings live: bake the index into the image
The corpus is static and the index is 49MB — smaller than the Python dependencies.

- No vector-DB service to run, no network hop, no cold-start indexing.
- Byte-identical reproducibility; rollback is redeploying an old tag.
- CI rebuilds the index **only** when `data/` or the embedding config changes.

A managed vector DB (Pinecone, Qdrant Cloud) is correct at millions of vectors that
change. You have 3,576 that don't. Revisit if the corpus becomes user-extensible.

### Topology
- **API:** FastAPI + baked index, one container → Fly.io or Railway.
- **UI:** Streamlit → HF Spaces (free tier) or the same container.
- **Generation:** managed API. Do **not** self-host the LLM. A cloud CPU box is as slow
  as the laptop; a GPU box is ~$0.5–1/hr to serve a portfolio demo.
- **Secrets:** platform secret store. Never `.env` in an image layer.

---

## Phase 4 — LLMOps / CI-CD

This is the part that distinguishes the project. The eval harness already exists; wiring
it into CI is what turns it from a script into engineering.

### 4a. Fix the harness blind spot first
`eval/golden.jsonl` is single-turn, so `run.py` never exercises the conversational path.
It scored `commentator-filter` at **1.000 while the app was broken** by a multi-turn
filter bug (see `eval/README.md`). A regression gate over a metric that cannot see your
failure modes is theatre. Add a multi-turn golden format
(`{turns: [...], expected_verse_ids}`) **before** gating on it.

### 4b. Eval-gated CI
- On every PR: lint, typecheck, unit tests, then `eval/run.py`.
- **Fail the build if recall@5 regresses** beyond a threshold; post the delta as a PR
  comment. Retrieval eval needs no LLM, so this is fast, cheap and deterministic.
- Implement the three hybrid diagnostic stubs in `eval/metrics.py` so CI can also report
  leg attribution and `pct_filters_excluded_gold` (which should stay at 0).

### 4c. Versioned index artifacts
Key the built index on `(corpus hash, embedding model, chunking version)`. A dimension
change must never silently corrupt a deploy — it should fail loudly at build time.

### 4d. Observability
- Structured per-turn logs: query, parsed filters, retrieved ids, `found_by`, latency,
  token counts.
- Tracing via Langfuse or Phoenix (both self-hostable, free).
- **Online eval:** sample real questions weekly into the golden set. This is the
  realistic route from 40 → 150 questions, and it keeps the eval honest as usage drifts.

---

## Sequencing

`docs/PLAN.md` holds the live, step-by-step ordering for the reranker / graph / de-slop
work. This table is the longer arc it sits inside.

| order | work | why here |
|---|---|---|
| 0 | ~~Verify `num_ctx` truncation~~ | moot once local generation is deleted — Gemini has no 2048-token default. Fold the prompt-size **logging** into Phase 1.2 instead |
| 1 | Managed generation; trim context | **done** for generation; the per-chunk size cap (1.2) is still open |
| 2 | **Reranker** (`docs/RERANKER.md`) | biggest recall win, no training, no re-index |
| 3 | Filter fix, concept lexicon, graph (`docs/GRAPH_RETRIEVAL.md`) | the capabilities hybrid cannot express |
| 4 | Multi-turn golden set | prerequisite for a trustworthy CI gate |
| 5 | Eval-gated CI + baked-index deploy | **CI gate exists** (`scripts/eval_gate.py`); it is gating a single-turn metric |
| 6 | Embedding fine-tune | only after the reranker plateaus |
| 7 | LLM fine-tune | only if recall@5 > 0.8 and errors are format-only |

The temptation is to start at 7. Starting at 7 is how the project stalls.
