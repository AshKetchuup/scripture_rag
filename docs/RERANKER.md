# Cross-encoder reranking — lecture + implementation plan

Companion to `docs/PLAN.md`. Stubs: `src/rerank.py`. This is **Track A** and the
highest expected return in the plan, because it needs no training, no new data and no
re-index.

Baseline it must beat (golden set **v2**, k=5, 40 questions):
`hybrid 0.4417 recall / 0.4396 MRR`. Only compare against rows from golden v2.

---

# Part 1 — Why a cross-encoder is a different kind of model

## 1.1 Bi-encoder vs cross-encoder

What you have today is a **bi-encoder**. `bge-base` embeds the query and the document
*separately*, into the same 768-dim space, and ranks by cosine. The document vector is
computed once at index time and never sees the query. That independence is exactly what
makes it fast — 3,576 vectors, one query vector, one nearest-neighbour search — and
exactly what caps its accuracy: the model must compress everything a document could ever
be relevant to into one fixed vector, before knowing what will be asked.

A **cross-encoder** takes the pair `(query, document)` as a single input and runs full
attention across both. Every query token can attend to every document token. It outputs
one relevance score. Nothing is precomputable, so it cannot search a corpus — scoring
3,576 pairs per query is not a search engine. But over ~30 candidates it is markedly more
accurate than the bi-encoder that produced them.

That asymmetry is the whole design:

```
BM25   ─┐
        ├─ RRF fuse ─> ~30 candidates ─> cross-encoder ─> top 5 ─> LLM
dense  ─┘
  cheap, wide, approximate              expensive, narrow, accurate
```

Retrieval optimises **recall** over the corpus. Reranking optimises **precision** within
what retrieval returned. They are not competing; the reranker can only ever reorder what
the first stage handed it.

## 1.2 The ceiling this does not raise

Say it out loud before measuring, so you are not surprised: **a reranker cannot retrieve
a verse the first stage missed.** Its ceiling is the recall of the candidate pool.

You should measure that ceiling first — it takes one eval run:

```bash
python eval/run.py --method hybrid --k 30 --n-chunks 200 --label "rerank ceiling: recall@30"
```

`recall@30` on the current hybrid retriever is the maximum `recall@5` any perfect
reranker could reach from a 30-candidate pool. If that number is 0.75, a reranker that
gets you from 0.44 to 0.60 is doing most of the work available. If it is 0.50, the pool
is the problem and you should widen it before tuning the reranker.

**Do this run first.** It is the single most informative 5 minutes in this track, and it
tells you in advance what a good result looks like.

---

# Part 2 — Design decisions

## 2.1 Where it goes in the pipeline

**After RRF fusion, before the top_k cut.** Inside `retrieve_hybrid()` in
`src/retrieval.py`, which currently does:

```python
for doc_id, rrf_score in reciprocal_rank_fusion([dense_ids, sparse_ids]):
    ...
    if len(hits) >= top_k:
        break
```

The `break` at `top_k` is the line that has to move. Build the full fused list (capped at
the pool), rerank it, then cut. Concretely: build hits up to `max(top_k, RERANK_POOL)`,
hand them to `rerank_hits`, return its output.

Two alternatives, both worse:

- **Rerank each leg separately, then fuse.** Loses the point — RRF exists to reconcile
  two incomparable score scales, and the cross-encoder produces one comparable scale for
  both legs at once. Reranking after fusion is strictly simpler.
- **Replace RRF with the reranker.** You would lose `found_by`, which is the field
  `leg_attribution` needs and the field the graph leg will extend. Keep the fusion; the
  reranker reorders its output.

## 2.2 Pool size

Cost is linear in pool size, quality is sublinear. Sweep it — 10, 20, 30, 50 — as four
eval rows. Expect returns to flatten around 30–50 on a corpus of 3,576 chunks.

Note the interaction with `CANDIDATE_POOL_MULTIPLIER` (currently 4, min 50): the fused
list must actually be at least `RERANK_POOL` long, or you are reranking a pool smaller
than you think. Assert it rather than discovering it in a results row.

## 2.3 The 512-token window — the pitfall specific to this corpus

Cross-encoders truncate hard at 512 tokens (~2,000 characters). Measured on this corpus:

| statistic | chars |
|---|---|
| median chunk | 752 |
| p90 | 2,209 |
| p99 | 5,568 |
| **max** | **35,403** |
| chunks over ~512 tokens | **414 of 3,576 (11.6%)** |

So 88% of chunks are scored whole and the long tail is truncated — and the long tail is
precisely the substantial scholarly commentary (Shankara on 18.66 is the 35k one). The
reranker will see its first 2,000 characters, which for a verse-by-verse gloss may be the
commentary on a different verse entirely.

Two things follow, and they are the reason `rerank_input_text()` is a separate function:

1. **The reranker's view of a passage need not be the string the LLM reads.** Truncate
   for scoring; pass the full text to generation. These are different jobs.
2. **A per-chunk size cap at index time is the real fix**, and it is already Phase 1.2 in
   `docs/ROADMAP.md`. Do it *after* the reranker, as its own measured change, or you will
   not know which of the two moved the number.

## 2.4 Chunks vs verses — the metric trap

`dedupe_to_verses` collapses hits to unique verses before scoring. The cross-encoder has
no such notion: given a query about 2.47, five commentaries on 2.47 may legitimately be
its five best-scoring chunks. That is:

- **recall@5 of at most 1 verse** — four slots wasted
- repetitive context for the generator

`scripts/parajnana.py` already solved the presentation half of this with
`select_passages(max_per_verse=...)`. The question here is whether the *retriever* should
enforce diversity or leave it to the caller. Both are defensible; they are not
comparable, so whichever you pick must be in the results.csv label. Watch
`mean_unique_verses` in the output — if it collapses after reranking, that is what
happened.

## 2.5 Model choice

`fastembed` already ships a cross-encoder API, so this adds **no new dependency** and no
torch:

```python
from fastembed.rerank.cross_encoder import TextCrossEncoder
scores = TextCrossEncoder(model_name=...).rerank(query, [doc1, doc2, ...])  # -> Iterator[float]
```

| model | size | notes |
|---|---|---|
| **`Xenova/ms-marco-MiniLM-L-6-v2`** | **0.08 GB** | **start here.** MS MARCO-trained, CPU-fast, the standard baseline |
| `Xenova/ms-marco-MiniLM-L-12-v2` | 0.12 GB | deeper, ~2x the compute |
| `BAAI/bge-reranker-base` | 1.04 GB | usually the strongest of these; 13x the download, much slower on CPU |
| `jinaai/jina-reranker-v1-turbo-en` | 0.15 GB | worth a row |

Run `TextCrossEncoder.list_supported_models()` to confirm what your installed version
offers before planning around a name.

**Start with MiniLM-L-6.** You have no GPU; the point of the first run is a number, not
the best possible number. Then run `bge-reranker-base` as a second row and let the eval
decide whether 13x the model is worth it. The scores are not comparable across models —
only the ranking they produce is — so never mix them in one run.

## 2.6 Latency budget

Measured today: retrieval 0.24s warm, generation 1.76s (Gemini flash-lite). Generation
dominates, so a reranker has real headroom — but it is paid on *every* query, and unlike
generation it cannot be streamed to hide it.

Budget **≤0.5s** for reranking 30 candidates. Measure it directly (`time.perf_counter`
around `rerank_hits`) and record it in the label. If MiniLM-L-6 blows that budget, cut
the pool before cutting the model.

Cold start matters too: the model loads lazily on first use, like bge. Add it to
`warm_up()` in `app/api.py` or the first request after a deploy pays for it.

---

# Part 3 — Implementation order

1. **Measure the ceiling** (§1.2). One eval run, no code.
2. **Implement the Week-3 diagnostics** in `eval/metrics.py` if you have not — you want
   `mean_first_hit_rank` before and after, because that is the statistic a reranker moves
   most visibly (it promotes correct verses from rank 7 to rank 2, which MRR flattens).
3. **`rerank_input_text()`** — decide the 512-token view.
4. **`rerank_hits()`** — score, sort, annotate `rerank_score` / `pre_rerank_rank`.
5. **Wire into `retrieve_hybrid()`** behind a flag, defaulting OFF, so every existing
   caller and results row stays valid while you measure.
6. **Plumb `eval/run.py`**: a `--rerank` flag and `--rerank-pool`, recorded in the row.
   Note `run.py` passes `n_chunks` as the retriever's `top_k`; the reranker's pool is a
   separate knob and both belong in the label.
7. **Sweep**: pool ∈ {10, 20, 30, 50} × model ∈ {MiniLM-L-6, bge-reranker-base}.
8. **Turn it on by default** only once a row justifies it, and raise the floors in
   `scripts/eval_gate.py` to match.

---

# Part 4 — What "done" looks like

A block of `results.csv` rows that supports a sentence like:

> Reranking the top 30 fused candidates with `ms-marco-MiniLM-L-6-v2` moved recall@5
> from 0.442 to X and mean first-hit rank from Y to Z, at +Ns per query. The pool's
> recall@30 was C, so the reranker captured (X−0.442)/(C−0.442) of the available
> headroom.

Acceptance:

- recall@5 **materially above 0.4417** on golden v2, or a labelled negative result.
- `mean_unique_verses` at k=5 has not collapsed (§2.4).
- rerank latency recorded, p50 end-to-end still under ~3s warm.
- `eval_gate.py` floors re-baselined in the same commit as the default flip.

**A negative result is a result.** "We measured a cross-encoder reranker on a 719-verse
corpus and it gained 1.5 points for 0.4s per query, so it is off by default" is a
stronger thing to be able to say than an unmeasured win. Write it in the label, keep the
row, and say so in `docs/ROADMAP.md`.

---

# Part 5 — After it works

Two follow-ups this unlocks, in order:

- **Cut `top_k` 5 → 3.** A reranker's whole job is that the top of the list is now
  trustworthy. Fewer, better passages means less context, lower cost and less room for
  the model to wander. Measure answer quality by hand on a dozen questions before
  committing — you have no generation metric yet.
- **Per-chunk size cap** (`docs/ROADMAP.md` Phase 1.2), which removes the truncation
  caveat in §2.3 and needs a re-index plus a fresh baseline row.

Reading list: `docs/RESOURCES.md` § Reranking.
