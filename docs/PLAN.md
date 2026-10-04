# The plan — reranker, graph, and de-slop

**Read this first.** It is the master ordering for the next phase of work. Each track has
its own spec:

| track | what | spec | stubs |
|---|---|---|---|
| **A** | Cross-encoder reranking | `docs/RERANKER.md` | `src/rerank.py` |
| **B** | Graph retrieval | `docs/GRAPH_RETRIEVAL.md` | `src/graph_retrieval.py`, `src/build_graph.py` |
| **C** | De-slop + remove the local-LLM path | `docs/CLEANUP.md` | — |

Reading list: `docs/RESOURCES.md`. Speed/deploy/LLMOps: `docs/ROADMAP.md`.

---

## Where you are

Measured, golden set **v2**, k=5, 40 questions:

| retriever | recall@5 | MRR |
|---|---|---|
| dense (bge + query prefix) | 0.3979 | 0.3873 |
| **hybrid (dense + BM25 + RRF)** | **0.4417** | **0.4396** |

Per category, hybrid: `thematic 0.778` · `sanskrit-term 0.750` · `verse-ref 1.000 (n=1)`
· `commentator-filter 1.000 (n=2)` — against `mind-and-discipline 0.125`,
`philosophy-and-life 0.250`, `practical-life 0.264`, `emotional-wellbeing 0.315`.

**The weak categories are the ones real users will ask.** 21 of the 40 questions are
`emotional-wellbeing` / `mind-and-discipline` / `practical-life`, and those score
0.13–0.32. That is the number this whole plan exists to move, and it is worth keeping in
view: the strong categories are the ones with lexical handles (a verse number, a Sanskrit
word), and the weak ones are pure paraphrase — a person describing a problem in their own
words and hoping the Gita answers it. Which is the actual product.

Latency, measured: retrieval 0.24s warm, generation 1.76s (Gemini flash-lite), cold start
8.4s. No GPU on this machine.

---

## Recommended order

Eight steps. The rule behind the ordering: **each step changes one variable and produces
one `results.csv` row.** Two changes in one row is a row you cannot interpret later.

| # | step | track | effort | why here |
|---|---|---|---|---|
| 0 | Delete the local-LLM path | **C1** | 2–3h | Both later tracks edit `src/embeddings.py`. Delete first or edit twice. |
| 1 | Implement the three Week-3 diagnostic metrics | — | 2h | The instrument. Every step below is judged with it. |
| 2 | **Cross-encoder reranker** | **A** | 6–8h | Biggest expected win, no training, no re-index. |
| 3 | Multi-value commentator filter + comparison intent | B (Part 2) | 4h | A correctness bug, not a ranking one. No reranker or graph can fix it. |
| 4 | Concept lexicon + BM25 query expansion | B (Part 3) | 4h | Fixes `sharanagati`-class misses with no graph at all. Reused three times. |
| 5 | New golden categories + `commentator_coverage` | B (Part 6) | 3h | **Required before step 6.** You cannot justify a graph on metrics that cannot see it. |
| 6 | **Build the graph, fuse it as a third RRF leg** | **B** | 7h | The capability nothing else provides: CITES edges and concept bridging. |
| 7 | Ablation table + the comment pass | B + **C2** | 4h | The deliverable, and the prose cleanup once the code has stopped moving. |

### Why the reranker before the graph

Three reasons, and they are the substance of this plan:

1. **It is the larger expected win for less work.** Two-stage retrieval with a
   cross-encoder is the standard, well-evidenced upgrade at this stage. A graph on a
   719-verse corpus is not — `docs/GRAPH_RETRIEVAL.md` §1.3 sets out why, and the 2026
   consensus is to exhaust hybrid retrieval before reaching for a graph.
2. **The reranker is what makes the graph leg safe.** Graph expansion *adds* candidates.
   More candidates at the same `k` means precision can drop, and overall recall@5 can get
   *worse* even when the graph is working. A cross-encoder sitting after the fusion is
   exactly the precision guard that absorbs that noise. Build the graph first and you are
   measuring expansion without a filter — you will get a worse number and draw the wrong
   conclusion.
3. **It does not touch the index.** No re-embed, no dimension change, no rebaselined
   gold. You can have a measured answer in an evening.

### Why steps 3 and 4 sit between them

They are not graph work, they take a day between them, and they will very likely move the
eval more than the graph will. Step 3 in particular is a **bug**: a two-commentator
question is hard-filtered to one commentator before any scoring happens, so the other
side of the comparison is not ranked low, it is absent. That is invisible to recall@5
(only 2 of 40 questions are `commentator-filter`) and obvious to any user who asks
"Shankara vs Ramanuja on 2.47".

If you want the reranker win earlier, **swapping 2 and 3 is fine.** Everything else is
load-bearing: 1 before 2 (no instrument, no result), 5 before 6 (no metric, no
justification), 0 before everything, 7 last.

### The one thing not to do

Do not start at step 6. A graph built before step 3 will *appear* to fix comparison
questions — because you will inevitably loosen the commentator filter while wiring up the
seeds — and you will credit the graph for a two-hour regex fix.

---

## Rules that hold across every step

**One variable per row.** `eval/run.py --label` is not decoration; it is the only thing
that makes `results.csv` readable in a month. Label with the change, not the date.

**Golden-set versions are not comparable.** v1 → v2 moved recall@5 from 0.3854 to 0.4417
without touching the retriever. Only compare rows within one version, and re-baseline
`scripts/eval_gate.py` floors whenever the gold changes. See `eval/README.md`.

**Keep negative results.** "We measured a graph leg and it cost 2 points of overall
recall while gaining 20 on concept-bridge" is a stronger thing to be able to say than an
unmeasured win. Put it in the label and in `docs/ROADMAP.md`.

**Re-baseline after any ingest change.** Steps 0 and the chunk-size cap both touch
indexing. A pure deletion that moves recall@5 was not a pure deletion.

**The division of labour** (`AGENTS.md`): ranking logic, metrics, prompts and the concept
lexicon are hand-written. Scaffolding, API glue, data munging and review are delegated.
The stubs raise `NotImplementedError` to mark that line — `src/rerank.py`,
`src/graph_retrieval.py`, and the three remaining functions in `eval/metrics.py`.

---

## What "finished" looks like

An ablation table in `docs/GRAPH_RETRIEVAL.md` §6.2, every row a real `results.csv` run:

| run | overall recall@5 | comparative | concept-bridge | cross-ref |
|---|---|---|---|---|
| dense | 0.3979 | | | |
| hybrid (today) | 0.4417 | | | |
| + reranker (step 2) | | | | |
| + multi-value filter (step 3) | | | | |
| + concept expansion (step 4) | | | | |
| + graph leg (step 6) | | | | |

Plus: no Ollama in the tree, no comment block over five lines outside the spec stubs, and
`eval_gate.py` floors raised to sit just under whatever the final row says.
