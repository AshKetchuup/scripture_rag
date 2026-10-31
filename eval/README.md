# eval/ — the evaluation harness (Weeks 2–3)

Measures **retrieval quality** against a frozen golden set. No LLM needed — this
only calls your retriever, so it's fast and cheap. Run it before and after every
change to see the delta.

## Files
| file | what | who writes it |
|---|---|---|
| `golden.jsonl` | frozen ground truth: `{question → expected_verse_ids}` | **you** (curate; expand to ~40) |
| `metrics.py` | `dedupe_to_verses`, `recall_at_k`, `reciprocal_rank` + Week-3 hybrid diagnostics | **you** (TODO stubs) |
| `run.py` | loads golden → retrieves → scores → appends to `results.csv` | done (plumbing) |
| `results.csv` | one row per run (the deliverable) | generated |
| `by_category.csv` | one row per run × category, joined on `run_id` | generated |
| `runs/*.csv` | per-question detail for failure analysis | generated |
| `../src/retrieval.py` | Week-3 hybrid (BM25 + RRF) + query filters | **you** (TODO stubs) |

## Hybrid stats in `results.csv`
recall@k and MRR say *whether* hybrid won. These say *why*. All are blank until the
matching stub in `metrics.py` is implemented — the run still completes.

| column | from | what it answers |
|---|---|---|
| `pct_correct_dense_only` / `_bm25_only` / `_both_legs` | `leg_attribution` | Is BM25 earning its place? `bm25_only` = correct verses dense would have missed entirely. `both_legs` = the legs agreed (stability, not necessity). |
| `pct_queries_filtered` | `filter_outcome` | How often `resolve_filters` parsed a hard constraint at all. |
| `pct_filters_excluded_gold` | `filter_outcome` | How often that constraint ruled the gold verse out. **Should be 0.** A `where` clause is unrecoverable — no ranking fixes a verse that never entered the pool. |
| `mean_first_hit_rank` | `first_hit_rank` | Mean rank of the first correct verse, over the questions where it was found. Catches 8→4 improvements that MRR flattens. |
| `mean_unique_verses` | run.py | Verses (not chunks) the retriever surfaced. Sanity check that `n_chunks >> k`. |

Percentages are over *correct verses* for the leg columns and over *queries* for the
filter columns — different denominators, deliberately. Blind spot: `filter_outcome`
can only check `chapter`/`verse`, because `golden.jsonl` is verse-level and carries no
commentator, so a wrong **commentator** filter is never counted as excluding.

## This week
1. **Expand `golden.jsonl`** to ~40 questions. Keep the categories (`thematic`,
   `verse-ref`, `sanskrit-term`, `commentator-filter`). **Verify every mapping** —
   the starter rows are examples, not gospel. Map 1–3 verses that *directly* answer.
2. **Implement the 3 functions in `metrics.py`** (spec is in each docstring).
3. **Baseline:** `python eval/run.py` → a `dense` row in `results.csv`. Record it.
4. **Implement hybrid** in `../src/retrieval.py` (BM25 + RRF + filters).
5. **A/B:** `python eval/run.py --method hybrid` → compare rows. Watch `verse-ref`
   jump (and note `commentator-filter` only moves once you add the metadata filter —
   a measured *negative* result for pure hybrid; great interview material).

## Run
```bash
python eval/run.py                    # dense baseline
python eval/run.py --method hybrid    # hybrid
python eval/run.py --k 10 --label "top_k sweep"
```
Runs on your laptop (bge embeds the query). To test the harness *logic* offline in a
firewalled box, `LOCAL_EMBED_BACKEND=hashing python eval/run.py` (numbers won't be
meaningful, but the loop executes).

## Golden set v2 — neighbouring verses in the same passage

The Gita argues in blocks, not in single verses: 2.47–2.49 are one karma-yoga
argument, 6.11–6.13 one meditation-posture instruction. v1 mapped exactly one verse
per block, so a retriever that returned 2.48 ("balanced in success and failure") for
*"how should one act toward the results of one's actions?"* scored **0.0** — a
labelling artefact, not a retrieval failure.

v2 adds a verse within ±2 of an existing gold verse **only when that verse, read
alone, answers the question**. 10 ids added across 8 of the 40 questions; nothing was
removed. Rejected examples show where the line is: 18.68 stayed out of the surrender
question (it is about *teaching* the secret, not surrender), 12.15 out of the envy
question (agitation, not envy), 2.54 out of the sthitaprajna question (it *asks* for
the description rather than giving it).

Two caveats, because they decide how much the numbers are worth:
- **Candidates were drawn from what the retriever surfaced in the top-5**, so the
  edit can only raise recall, never lower it. Every added id is individually correct,
  but coverage is biased. An unbiased re-annotation sweeps every ±2 neighbour
  regardless of retrieval and *will* pull some numbers back down (e.g. 2.19/2.21 also
  answer "is the soul destroyed when the body dies?" and neither is retrieved).
- **Numbers are only comparable within one version of the golden set.** Re-annotating
  moves recall without touching the retriever, so `results.csv` rows from before
  `2026-07-26` are a different measurement, not a worse one. Same for the eval-gate
  floors in `scripts/eval_gate.py` — re-baseline them whenever the gold changes.

## Known gap: the harness is single-turn
`golden.jsonl` is one question per row, so `run.py` never exercises the *conversational*
path. That matters: the bug where the app denied Shankara commented on 18.66 was a
multi-turn filter bug — `condense_retrieval_query` folded prior turns into the query,
and the filter parser took the **oldest** verse/commentator mention from the blob
instead of the live one. Retrieval scored a perfect `commentator-filter` 1.000 in this
harness the entire time the app was broken. A metric that can't see the failure mode
won't warn you about it. Worth adding a multi-turn golden format
(`{turns: [...], expected_verse_ids}`) before trusting these numbers as end-to-end.

**Now covered by `eval/tau/`**: a τ-bench-style conversation benchmark (simulated
users, grounded-citation grading, pass^k). See `eval/tau/README.md`.

## The deliverable
A `results.csv` with measured deltas, e.g.
`recall@5 0.71 → 0.89 overall, 0.20 → 0.95 on verse-ref, after BM25 + RRF hybrid.`
