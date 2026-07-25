# eval/ — the evaluation harness (Weeks 2–3)

Measures **retrieval quality** against a frozen golden set. No LLM needed — this
only calls your retriever, so it's fast and cheap. Run it before and after every
change to see the delta.

## Files
| file | what | who writes it |
|---|---|---|
| `golden.jsonl` | frozen ground truth: `{question → expected_verse_ids}` | **you** (curate; expand to ~40) |
| `metrics.py` | `dedupe_to_verses`, `recall_at_k`, `reciprocal_rank` | **you** (TODO stubs) |
| `run.py` | loads golden → retrieves → scores → appends to `results.csv` | done (plumbing) |
| `results.csv` | the table of runs (the deliverable) | generated |
| `../src/retrieval.py` | Week-3 hybrid (BM25 + RRF) + query filters | **you** (TODO stubs) |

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

## The deliverable
A `results.csv` with measured deltas, e.g.
`recall@5 0.71 → 0.89 overall, 0.20 → 0.95 on verse-ref, after BM25 + RRF hybrid.`
