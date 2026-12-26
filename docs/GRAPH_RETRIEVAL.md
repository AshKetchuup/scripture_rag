# Graph retrieval — lecture + implementation plan

**Track B** of `docs/PLAN.md`; companion to `docs/ROADMAP.md` (Week 4). Scheduled *after*
the cross-encoder reranker (`docs/RERANKER.md`) — see §1.4 for why that ordering is not
arbitrary.

Read the diagnosis first: **two of the three problems you want a graph to solve are not
graph problems**, and building a graph before fixing them will hide the real bugs behind
a more impressive-looking system.

Baseline to beat, golden set **v2**, k=5, 40 questions: `hybrid 0.4417 / 0.4396`,
`dense 0.3979 / 0.3873`. The v1 numbers quoted below (0.3604, 0.3854, …) are from a
different labelling of the gold and are kept only to show the deltas they were measured
as. Never compare a v1 row with a v2 row.

---

# Part 0 — Diagnosis (measured, not assumed)

## 0.1 Comparison questions: this is a FILTER bug, not a missing graph

Measured against the live index:

```
Q: How does Shankara compare with Ramanuja on 2.47?
   filters -> {'chapter': 2, 'verse': 47, 'commentator': 'raman'}
   commentators retrieved -> ['raman']        <-- 1 hit. Shankara excluded.

Q: Compare Prabhupada and Sivananda on surrender
   filters -> {'commentator': 'siva'}
   commentators retrieved -> ['siva']

Q: What is the difference between Shankaracharya and Ramanuja on renunciation in 18.66?
   filters -> {'chapter': 18, 'verse': 66, 'commentator': 'raman'}
   commentators retrieved -> ['raman']
```

`parse_query_filters()` returns **one** `commentator` key. `last_commentator()` picks the
last name mentioned, and `to_chroma_where()` turns it into `$eq`. So a two-commentator
question is hard-filtered to one commentator **before any scoring happens**. The other
side of the comparison is not ranked low — it is *absent from the candidate pool*.

The model then does the only honest thing available: it fails to compare.

**A graph cannot fix this.** The filter constrains the dense leg's `where` clause and the
sparse leg's Python predicate alike, and it would constrain a graph seed identically. You
would build the whole thing and the query would still return one commentator.

This is the same defect class as the Shankara/18.66 bug: a **single-valued filter applied
to a query that is inherently multi-valued.**

## 0.2 Sanskrit terms: this is mostly a TOKENIZATION bug

```
'What does sthitaprajna mean?'  -> BG2.54, BG4.23, BG2.57   (2.54 correct)
'Explain sharanagati'           -> BG18.41, BG14.1, BG18.13  (should be BG18.66)
'What is nishkama karma?'       -> BG4.21, BG4.17, BG18.18   (should be BG2.47)
```

Why. The corpus stores IAST with diacritics; you type ASCII:

```
BG2.54 actual tokens : ['sthitadhīḥ', 'sthitaprajñasya']
after folding        : ['sthitadhih', 'sthitaprajnasya']
'sthitaprajna' in BG2.54 tokens? False

chunks containing diacritics: 3576/3576
```

`tokenize()` is `re.findall(r"\w+", text.lower())`. `sthitaprajña` and `sthitaprajna` are
different tokens, so **BM25 scores them as unrelated**. Every chunk in the corpus is
affected. The entire Sanskrit lexical surface is invisible to an ASCII query.

Note the second, distinct failure: `sharanagati` and `nishkama karma` are *concepts* that
never appear as literal strings in the verses at all. Folding will not find them. That
half is a genuine **vocabulary-bridging** problem — and it is the one a concept layer
legitimately solves.

## 0.3 What is actually left for a graph

| your problem | real cause | right fix |
|---|---|---|
| comparison fails | single-valued commentator filter | multi-value filter + comparison intent (Part 2) |
| Sanskrit literal terms miss | diacritic/tokenization mismatch | Unicode folding in `tokenize()` (Part 3) |
| Sanskrit *concepts* miss | no vocabulary bridge | concept lexicon → query expansion (Part 3) |
| "what else teaches this?" | no relation between docs | **graph** (Part 4–6) |
| "what does Shankara link 18.66 to?" | cross-references never extracted | **graph** (Part 5) |

Build in that order. The first three are hours of work and will move your eval more than
the graph will.

---

# Part 1 — Lecture: what a graph actually adds

## 1.1 The three retrieval paradigms

Everything you have today scores **query → document** independently for each document:

- **Dense (bge + Chroma).** Embed query and document into the same vector space; rank by
  cosine. Strong on paraphrase and concept ("calm my mind" → verses on equanimity). Blind
  to rare tokens and exact identifiers.
- **Sparse (BM25).** Term-frequency overlap with IDF weighting. Strong on rare exact
  tokens (names, `18.66`, distinctive Sanskrit). Blind to synonymy.

You fuse them with RRF, which is correct and is why `verse-ref` went 0.000 → 1.000.

But both are **single-hop and document-independent**. Neither can express *"this verse is
related to that verse."* No amount of embedding quality gives you that, because the
relation isn't in the text of either document alone — it's in the structure *between*
them.

- **Graph.** You define nodes and typed edges, then retrieval becomes **seed + traverse**.
  The unit of value is the *edge*, which encodes knowledge no single chunk contains.

## 1.2 The mental model

Hybrid retrieval answers: *"which chunks look like this query?"*

Graph retrieval answers: *"starting from the chunks that look like this query, what is
**connected** to them, and how strongly?"*

Concretely: `sharanagati` embeds poorly and matches no literal token, so both legs fail.
But if `sharanagati` is a **concept node** with an edge to BG18.66 (because you asserted
that edge, or extracted it from a commentary), then a graph walk reaches BG18.66 in one
hop from a term that appears nowhere in the verse.

That is the capability you're missing. Not comparison — *bridging*.

## 1.3 The honest caveat

GraphRAG is fashionable and **frequently underperforms** a good hybrid + reranker on small
corpora. Your corpus is 719 verses. Reasons to keep expectations calibrated:

- Graph expansion **adds** candidates. More candidates with the same `k` means precision
  can *drop*. Overall recall@5 may get worse even as the graph does its job.
- Edge quality is everything. An LLM-extracted concept graph with 30% noisy edges will
  actively mislead traversal.
- Most of graph retrieval's famous wins are on corpora where entities recur across
  thousands of documents. You have 5 commentators and 719 verses.

**So do not judge the graph on overall recall@5.** Judge it on new eval categories built
for the capability (`comparative`, `concept-bridge`, `cross-reference`). If it doesn't win
there, it has no justification — and "we measured it and it didn't help" is a genuinely
strong result to be able to state.

## 1.4 Why the reranker comes first

The dilution problem above has a direct remedy, and it is the reason `docs/PLAN.md` puts
the cross-encoder ahead of this track. Graph expansion widens the candidate pool; a
cross-encoder sitting *after* the fusion is precisely the precision filter that makes a
wider pool safe to produce. Three legs feeding thirty candidates into a reranker that
keeps five is a coherent design. Three legs feeding five candidates straight to the LLM
is a coin flip weighted by RRF.

So build the reranker first, then measure the graph leg **with reranking on**. Measuring
it without is measuring expansion with no filter, which will understate the graph and
send you tuning edge weights to fix a problem that lives in a different stage.

---

# Part 2 — Fix comparison first (no graph)

Target: `src/retrieval.py`.

## 2.1 Make the commentator filter multi-valued

`parse_query_filters` currently keeps one commentator. It must return **all** named:

- Replace `last_commentator()` usage for filtering with an `all_commentators()` that
  returns an ordered, de-duplicated list of every alias match.
- Keep position-ordering (most recent last) — you still need "which one is *primary*" for
  single-commentator follow-ups.
- Emit `{"commentator": ["sankar", "raman"]}` when several are named.

`to_chroma_where()` then needs `$in` rather than `$eq` for list values, and
`matches_filters()` needs a membership test instead of equality. Both are small, local
changes; keep them symmetric or the two legs will disagree about the candidate pool.

**Careful with `resolve_filters()`:** history inheritance must not merge a commentator
from three turns ago into a live two-commentator comparison. The live turn specifying
*any* commentator should suppress inheritance entirely — it already does, because
inheritance is gated on `"commentator" not in filters`. Verify with a test.

## 2.2 Detect comparison intent

Regex for `compare|difference|differ|versus|vs\.?|contrast|how does .* differ` and set a
`comparison` flag. When set:

- **Pivot to verse-level.** Find the best-matching *verse* first, then deliberately fetch
  **every** named commentator's chunk for that verse. A comparison needs both sides on the
  same verse; ordinary ranking gives you no such guarantee.
- **Bypass the per-verse diversity cap.** `select_diverse_verses(max_per_verse=2)` in
  `scripts/parajnana.py` is actively wrong here — a comparison of 3 commentators on one
  verse needs 3 chunks of the same verse. Pass `max_per_verse=0` when comparing.
- **Raise `top_k`.** Two full commentaries is a lot of context; make sure you aren't
  truncating (see the 35,521-char chunk in `docs/ROADMAP.md`).

## 2.3 Prompt

`GROUNDED_ANSWER_SYSTEM_PROMPT` never mentions comparison. Add an instruction: when the
question is comparative and passages from multiple commentators are present, structure the
answer per commentator, then state points of agreement and divergence explicitly, citing
`(chapter.verse, commentator)` on both sides. Also: if only one commentator's passage is
present, **say so** rather than inventing the other's position. That guard matters — the
failure mode you'd get otherwise is a confidently hallucinated Ramanuja.

## 2.4 Eval

Add a `comparative` category to `eval/golden.jsonl`. Note the metric problem:
`expected_verse_ids` is verse-level, so it **cannot** express "both `sankar` and `raman`
chunks must be present." You need a chunk-level or commentator-coverage assertion. Suggest
an optional `expected_commentators` field and a `commentator_coverage` metric. Spec it,
write it yourself.

---

# Part 3 — Fix Sanskrit second (still no graph)

## 3.1 Unicode folding — **DONE**

Implemented in `fold_diacritics()` / `tokenize()` in `src/retrieval.py`.
Measured effect (hybrid, k=5): `sanskrit-term` recall **0.500 → 0.750**; overall
0.3604 → 0.3854 (combined with the bge query prefix, Part 3.1b).

Verified afterwards, and it confirms the split diagnosed above:

```
'What does sthitaprajna mean?' -> BG2.54 HIT     (literal term — folding fixed it)
'svadharma'                    -> BG18.47 HIT    (literal term — folding fixed it)
'Explain sharanagati'          -> BG18.66 MISS   (concept, never appears literally)
'What is nishkama karma?'      -> BG2.47  MISS   (concept, never appears literally)
```

The two remaining misses are exactly the **vocabulary-bridging** half — they need the
concept lexicon (3.2) and/or the graph, not tokenization. Devanagari is left intact
(its virama/nukta are combining marks too); see the docstring.

## 3.1b bge asymmetric query prefix — **DONE, and it was the biggest single win**

`BAAI/bge-*-v1.5` expects an instruction prefix on the **query** and none on the
**document**. `embed_texts()` treated both identically, so every query was embedded in
document mode. Fixed with `rag.embed_query()`; **no re-index needed**, since documents
were already correct.

| config | recall@5 | MRR |
|---|---|---|
| dense, before | 0.2875 | 0.3102 |
| dense, after | **0.3833** | 0.3359 |
| hybrid, before | 0.3604 | 0.3509 |
| hybrid, after | **0.3854** | 0.3679 |

Uncomfortable implication worth owning: `dense+prefix` (0.3833) ≈ `hybrid+prefix`
(0.3854). Most of the original Week-3 hybrid gain was **compensating for a
misconfigured dense retriever**, not adding independent signal. BM25 still clearly owns
`verse-ref` (1.000) and contributes to `sanskrit-term`, so it stays — but the honest
claim is narrower than "hybrid beat dense by 7 points".

## 3.1c Old notes (kept for context)

Normalise NFKD and strip combining marks in `tokenize()`, so `sthitaprajña` → `sthitaprajna`.

- Apply to **both** corpus and query — asymmetric normalisation is worse than none.
- This changes BM25 tokens, so the cached index must be rebuilt; fold it into the
  index signature.
- Consider also folding in the *dense* path: bge handles diacritics tolerably, so measure
  before changing embedding inputs (that would force a full re-index).
- Stemming/prefix matching is a separate question: `sthitaprajnasya` (genitive) still isn't
  `sthitaprajna`. Sanskrit inflection is heavy. A cheap mitigation is character n-gram
  matching or allowing prefix hits for long rare tokens. Do not build a Sanskrit stemmer.

## 3.2 The concept lexicon — build this once, use it three times

`CONCEPT_LEXICON` in `src/graph_retrieval.py` is an empty dict. It is the highest-leverage
artifact in this whole plan, because it powers:

1. **Query expansion** (Part 3.3) — fixes `sharanagati` with no graph at all
2. **Concept nodes** in the graph (Part 5)
3. **Explainability** — "matched because this verse teaches *nishkama karma*"

Shape: canonical concept → surface forms (IAST, ASCII, Devanagari, English glosses).

```
"sharanagati": ["śaraṇāgati", "sharanagati", "surrender", "taking refuge", "prapatti"]
"nishkama_karma": ["niṣkāma karma", "nishkama karma", "desireless action",
                   "action without attachment to fruits"]
```

**How to build it (2–3 hours):** have Gemini propose ~80 core Gita concepts with surface
forms, then **curate by hand**. Do not ship LLM output unreviewed — a wrong alias creates
a wrong edge, and wrong edges are worse than missing ones because traversal amplifies
them. This curation is exactly the "brains by hand" work in `AGENTS.md`; the LLM is doing
data entry, you are doing the judgement.

Sanity-check it against `eval/golden.jsonl`: every `sanskrit-term` question's expected
verse should be reachable via some concept.

## 3.3 Query expansion

If a query contains a known surface form, expand the **BM25 query only** with the other
surface forms. Leave the dense query alone — bge already handles the English glosses, and
stuffing synonyms into an embedding query dilutes it.

Measure this on its own before building any graph. My expectation: this alone fixes most
of the `sanskrit-term` category, and it is perhaps 60 lines.

---

# Part 4 — Graph design

Now the graph proper, for the capability that genuinely needs it.

## 4.1 Schema

Nodes:

| type | count | id |
|---|---|---|
| `verse` | 719 | `BG2.47` |
| `chunk` | 3576 | `BG2.47::raman` |
| `commentator` | 5 | `raman` |
| `chapter` | 18 | `ch2` |
| `concept` | ~80 | `nishkama_karma` |

Edges (all typed, all with a `weight`):

| edge | source | why it matters |
|---|---|---|
| `chunk -COMMENTS_ON-> verse` | structural | groups the 5 commentaries |
| `chunk -BY-> commentator` | structural | commentator-scoped traversal |
| `verse -IN_CHAPTER-> chapter` | structural | thematic locality, cheap |
| `verse -MENTIONS-> concept` | lexicon match | **the vocabulary bridge** |
| `verse -CITES-> verse` | **regex over commentary text** | **the best edge you have** |
| `concept -CO_OCCURS-> concept` | co-occurrence stats | soft semantic neighbourhood |

## 4.2 The CITES edge is your unfair advantage

Commentators cross-reference constantly. Shankara's 18.66 commentary literally contains
`(Ka.U. 1.2.24)` and quotes other Gita verses. You **already have the regex**:
`VERSE_REF_RE` in `src/retrieval.py`.

Run it over all 3,576 chunk texts and you get a real citation graph — built from the
scholarship itself, not from an LLM's guesses. That is high-precision, explainable, free,
and unique to this corpus. It directly answers "what does Shankara connect 18.66 to?",
which is a question your current system cannot even represent.

Watch out: references to *other scriptures* (Kaṭha Upaniṣad, Mahābhārata) will match the
same numeric pattern. Either restrict to plausible Gita ranges (chapter 1–18, verse ≤ 78)
or capture the scripture prefix and make non-Gita references their own node type. The
latter is more interesting and barely more work.

## 4.3 Weighting

Do not leave every edge at weight 1.0. A `CITES` edge is far stronger evidence of
relatedness than `IN_CHAPTER`. Suggested starting point, to be tuned by eval:

```
CITES 1.0 | MENTIONS 0.8 | COMMENTS_ON 0.6 | CO_OCCURS 0.4 | IN_CHAPTER 0.2
```

Also normalise for hub nodes. BG2.47 is cited by everything; without damping it will be
returned for every query. This is the single most common way concept graphs fail — a few
super-hubs swallow all traversal mass.

## 4.4 Persistence

`GRAPH_PATH` is `data/processed/graph.gpickle`. `networkx` is already a dependency.

- Prefer a portable format over pickle if you can (`graphml`/JSON) — pickle is
  version-fragile and unsafe to load from untrusted sources.
- Version the artifact on `(corpus hash, lexicon version, extraction version)`, same
  discipline as the vector index in `docs/ROADMAP.md`.
- It'll be small (a few thousand nodes) — bake it into the deploy image like Chroma.

---

# Part 5 — The retrieval algorithm

## 5.1 Architectural decision: graph is a THIRD LEG, not a replacement

This is the most important design point in the document.

Your `reciprocal_rank_fusion()` already accepts `list[list[str]]` — an arbitrary number of
ranked lists. So:

```
dense_ids   ─┐
sparse_ids  ─┼─> reciprocal_rank_fusion([dense, sparse, graph]) -> fused ranking
graph_ids   ─┘
```

Adding graph as a third list is a **one-line change to the fusion call**. No rewrite, no
parallel pipeline, and you keep every property that already works. `retrieve_graph()` as a
standalone retriever (the current stub signature) is worth building only as a *diagnostic*
so you can measure the graph leg in isolation.

Recommend: implement `graph_candidates()` mirroring `dense_candidates()` /
`sparse_candidates()`, then extend `retrieve_hybrid()` to fuse three legs behind a flag.

## 5.2 Seeding

**Do not build a separate query→graph entry point.** Seed from what already works:

1. Run the existing hybrid retrieval, take top-N chunks (N ≈ 10–20).
2. Map to seed **verse** nodes.
3. Additionally seed any **concept** nodes whose surface forms appear in the query — this
   is what rescues `sharanagati`, because the concept node is reachable from the query
   even when no verse is.

Seeding from your strongest existing signal is why this composes instead of competing.

## 5.3 Traversal and scoring

Two options; start with the first.

**(a) Weighted BFS with decay.** From each seed, walk ≤2 hops. Score:

```
score(v) = Σ over paths  seed_weight(s) × Π edge_weights × decay^hops
```

`decay ≈ 0.5`. Transparent, debuggable, easy to explain in an interview. Cap the frontier
or a hub will explode it.

**(b) Personalised PageRank.** `networkx.pagerank(G, personalization=seed_weights)`.
Principled, handles hubs better, one line. Harder to explain *why* a given verse ranked
where it did — and explainability is half the point of building a graph.

Start with (a). Move to (b) only if the eval says so.

**Hop limit: 2.** At 3 hops on a corpus this small you reach most of the graph and the
ranking becomes noise. `expand_one_hop()`'s existing signature is the right primitive —
compose it for hop 2 rather than writing a separate two-hop function.

## 5.4 Guard against dilution

Graph expansion adds candidates, and RRF gives every leg a vote. If the graph leg is noisy
it will drag good dense hits down. Mitigations:

- Weight the legs in RRF (currently all equal). A `leg_weight` multiplier on `1/(k+rank)`
  is a small change and lets you tune the graph's influence from 0 upward.
- Only activate the graph leg when it has something to say — e.g. a concept node matched,
  or the query looks relational (`related`, `similar`, `elsewhere`, `also`, `connect`).
  Always-on graph expansion on a simple `verse-ref` query is pure downside.

Your `found_by` field already distinguishes legs; extend it to `"graph"` and your
`leg_attribution` metric will tell you immediately whether the graph is earning its place.
That metric was designed for exactly this question.

---

# Part 6 — Evaluation

The graph is unjustified until measured. Non-negotiable.

## 6.1 New golden categories

- `comparative` — needs `expected_commentators` (Part 2.4)
- `concept-bridge` — Sanskrit/English concept with no lexical overlap with the verse
  (`sharanagati` → BG18.66, `nishkama karma` → BG2.47)
- `cross-reference` — "what does Shankara connect 18.66 to?" — only the CITES graph answers these

~10 questions per category minimum, or per-category means are noise. You have `n=1` for
`verse-ref` today; do not repeat that.

## 6.2 Ablation table

This is the deliverable, and it's what makes the work legible to an interviewer:

| run | overall recall@5 | comparative | concept-bridge | cross-ref |
|---|---|---|---|---|
| dense | 0.3979 | | | |
| hybrid (current) | 0.4417 | | | |
| + cross-encoder reranker (`docs/RERANKER.md`) | | | | |
| + multi-value filter (Part 2) | | | | |
| + concept expansion (Part 3) | | | | |
| + graph leg (Part 5) | | | | |

All rows on golden **v2**. If you re-annotate the gold mid-way, the table restarts —
that is the cost of re-labelling and the reason to finish the ablation before touching
`golden.jsonl` again.

Each row is one `eval/run.py` invocation with a `--label`. `by_category.csv` gives the
per-category columns via `run_id`.

**Predicted result, stated in advance so you can be wrong honestly:** Parts 2 and 3 move
the numbers substantially. The graph leg improves `concept-bridge` and `cross-reference`
while leaving overall recall roughly flat or slightly down. If that's what happens, say so
plainly — a measured, well-explained negative result is stronger evidence of engineering
judgement than an unmeasured win.

---

# Sequencing

Mirrors `docs/PLAN.md`; this table is the graph-track detail.

| # | work | effort | expected impact |
|---|---|---|---|
| 0 | ~~bge query prefix~~ **DONE** | — | dense 0.2875 → **0.3833** (v1 gold) |
| 0b | ~~Unicode folding in `tokenize()`~~ **DONE** | — | `sanskrit-term` 0.500 → **0.750** |
| 0c | Week-3 diagnostic metrics + cross-encoder reranker | — | separate tracks — `docs/RERANKER.md`. Do both before step 1 |
| 1 | Multi-value commentator filter + `$in` | ~2h | **fixes comparison outright** |
| 2 | Comparison intent + prompt + diversity bypass | ~2h | makes answers actually comparative |
| 4 | Concept lexicon (~80 terms, curated) | ~3h | reused 3 times |
| 5 | Query expansion from lexicon | ~1h | likely fixes most `sanskrit-term` |
| 6 | New golden categories + `commentator_coverage` | ~3h | **required before 7** |
| 7 | `build_graph.py`: nodes, MENTIONS, CITES | ~4h | the citation graph |
| 8 | `graph_candidates()` + third RRF leg | ~3h | the actual graph retrieval |
| 9 | Ablation table, tune weights | ~2h | the deliverable |

Steps 1–5 are not graph work and will very likely outperform the graph. Do them first. If
you build the graph first, it will appear to fix comparison questions (because you'll
inevitably loosen the filter while wiring it up) and you will draw the wrong conclusion
about why.

Per `AGENTS.md`, the retrieval logic here is yours to write. The stubs in
`src/graph_retrieval.py` already have the right signatures; this document is the spec.

---

# Status: built (2026-12-26), awaiting ASH's review

ASH asked for the whole of it, including the parts `AGENTS.md` reserves, and will review the
code afterwards. Where the build differs from the plan above, this section wins.

| file | what it holds |
|---|---|
| `src/concepts.json` | the lexicon: 71 topics. **A draft.** Edit it by hand, then run the export below |
| `src/concepts.py` | matching: folded tokens, longest phrase wins |
| `src/build_graph.py` | nodes, MENTIONS, CO_OCCURS, verse links. `--samples 50` prints links to check |
| `src/graph_retrieval.py` | seeds, the two-hop walk, the third RRF leg |
| `scripts/export_graph.py` | writes `web/src/data/graph.json` for the `/graph` page; CI fails if stale |

**Differences from the plan.** The graph is built in memory at start-up (about 3s) from the
same chunks as BM25, not loaded from a file, so it cannot go stale. Seeds are the topics a
question names, plus the verses the other legs found at a low weight. A question about links
("what does Ramanuja connect 18.66 to?") treats its verse as a seed and not as a filter.

**Measured** in CI, golden v2, k=5, 40 questions:

| run | recall@5 | MRR |
|---|---|---|
| hybrid | 0.442 | 0.440 |
| + graph, leg weight 0.5 | 0.481 | 0.480 |
| **+ graph, leg weight 1.0 (served)** | **0.515** | **0.513** |
| + graph, 1.0, everyday `ask` words removed | 0.515 | 0.503 |
| + graph, leg weight 2.0 | 0.571 | 0.544 |
| + graph, 2.0, everyday `ask` words removed | 0.521 | 0.487 |

Read the last four rows together. The `ask` words were written by someone who could see the
golden questions, so gains that need them may not hold for real users. At weight 1.0 the gain
survives without them; at 2.0 most of the extra does not. Hence 1.0. The golden set has no
`concept-bridge` or `cross-reference` questions yet (Part 6.1), so what the graph is best at
is still unmeasured, and 40 questions is a small sample.

**Links, up to 50 of each type read by Claude:** all 30 CITES and all SEE_ALSO read were right;
2 of 50 CITES_BARE pointed at another scripture, and both patterns are now filtered.
