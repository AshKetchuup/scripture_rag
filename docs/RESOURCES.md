# Resources

Curated, not exhaustive. Ordered within each section: **read the first one or two, skim
the rest when you hit the specific problem they address.** Links verified 2026-09-22.

Everything here is reading material. The implementation specs live in
`docs/RERANKER.md`, `docs/GRAPH_RETRIEVAL.md` and `docs/CLEANUP.md`.

---

## Track A — Reranking (cross-encoders)

**Start here, in this order:**

1. [Retrieve & Re-Rank — Sentence Transformers](https://sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html)
   The canonical explanation of two-stage retrieval, with the bi-encoder/cross-encoder
   diagram that makes the whole architecture obvious. Read this before writing anything.
2. [Rerankers and Two-Stage Retrieval — Pinecone](https://www.pinecone.io/learn/series/rag/rerankers/)
   The same idea from the RAG-practitioner angle, with the recall-vs-precision framing
   used in `docs/RERANKER.md` §1.1. Vendor-published but not vendor-locked.
3. [Reranking with FastEmbed — Qdrant](https://qdrant.tech/documentation/fastembed/fastembed-rerankers/)
   **The API you will actually call.** `TextCrossEncoder.rerank(query, docs) ->
   Iterator[float]`, plus the supported-model table (sizes and licences) that
   `docs/RERANKER.md` §2.5 is drawn from. No torch required.

**Reference, when you need it:**

- [CrossEncoder usage](https://sbert.net/docs/cross_encoder/usage/usage.html) ·
  [API reference](https://sbert.net/docs/package_reference/cross_encoder/cross_encoder.html)
  — for the sentence-transformers path, if fastembed's model list runs out. Pulls torch.
- [`cross-encoder` models on Hugging Face](https://huggingface.co/cross-encoder) — the
  MS MARCO family, including `ms-marco-MiniLM-L-6-v2`, the model to start with.
- [`BAAI/bge-reranker-base`](https://huggingface.co/BAAI/bge-reranker-base) ·
  [`BAAI/bge-reranker-v2-m3`](https://huggingface.co/BAAI/bge-reranker-v2-m3) — the
  stronger, heavier option. Same family as your `bge-base-en-v1.5` embedder.
- [BGE reranker tutorial](https://bge-model.com/tutorial/5_Reranking/5.1.html) — short,
  code-first, from the model's own authors.
- [FlagEmbedding (BAAI)](https://github.com/FlagOpen/FlagEmbedding) — source for both the
  embedder and the reranker you are using. Worth a browse to see what the query
  instruction prefix actually is in the training code.

**Later, only if the reranker plateaus:**

- [Training Cross Encoders](https://sbert.net/docs/cross_encoder/training_overview.html)
  — fine-tuning a reranker on your own pairs. Cheaper than fine-tuning the embedder,
  because you do not have to re-index. Relevant after Track A's sweep, not during it.

---

## Track B — Graph retrieval

Read `docs/GRAPH_RETRIEVAL.md` Part 0 first: two of your three motivating problems are
not graph problems. These links are for the third.

1. [NetworkX documentation](https://networkx.org/documentation/stable/) — already a
   dependency. You need `Graph`/`MultiDiGraph`, edge attributes, and
   `read_graphml`/`write_graphml` for the portable persistence in §4.4.
2. [`networkx.pagerank`](https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.link_analysis.pagerank_alg.pagerank.html)
   — the `personalization` parameter is Personalised PageRank, option (b) in §5.3. One
   line, handles hub nodes properly. Start with weighted BFS anyway; come here when the
   eval says hubs are swallowing traversal mass.
3. [Microsoft GraphRAG](https://microsoft.github.io/graphrag/) ·
   [source](https://github.com/microsoft/graphrag) — the reference implementation that
   made this fashionable. **Read it for the concepts (entity extraction, community
   summarisation), do not adopt it.** It assumes LLM-extracted entities over a large
   corpus; you have 719 verses and a hand-curated lexicon, which is a better fit for your
   data and far more explainable.
4. [LightRAG](https://github.com/HKUDS/LightRAG) — a much smaller graph-RAG design.
   Closer in spirit to what you are building, and a useful read on cheap graph indexing.
5. [When GraphRAG Is Overkill](https://hackernoon.com/when-graphrag-is-overkill-a-break-even-test-for-plain-rag-graphs-and-hybrid-search)
   — the counter-argument, and the one your corpus size makes relevant. The 2026
   consensus is *exhaust hybrid retrieval first*; you are doing exactly that, which is
   why the graph is scheduled last.

**Background on the fusion you already have:**

- [Reciprocal Rank Fusion (Cormack, Clarke & Buettcher, SIGIR 2009)](https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf)
  — six pages. The source of the `k=60` in `src/retrieval.py`, and it explains why a
  rank-based fusion needs no score normalisation. Read it before adding a third leg.

---

## Evaluation (applies to both tracks)

1. [Hamel Husain — Your AI Product Needs Evals](https://hamel.dev/blog/posts/evals/)
   — already on your Week-2 reading list. The argument for looking at your own failure
   cases by hand, which is what `eval/runs/*.csv` is for.
2. [Ragas](https://docs.ragas.io) — LLM-judge metrics for **generation** (faithfulness,
   answer relevancy). This is the missing half: everything in `eval/` today measures
   retrieval only, and `docs/ROADMAP.md` Phase 2c gates LLM fine-tuning on having it.
3. [BEIR](https://github.com/beir-cellar/beir) — the benchmark most retrieval papers
   report on. Useful for calibrating what recall@5 numbers are actually good; the honest
   answer is that they are corpus-dependent, which is why your own golden set is the only
   number that means anything here.
4. [Anthropic — Contextual Retrieval](https://www.anthropic.com/news/contextual-retrieval)
   — prepending a short generated context blurb to each chunk before embedding. Directly
   applicable: your chunks are commentary that often does not name the verse it is
   discussing. Worth a measured row after Track A.

---

## Operations (Phase 4 in `docs/ROADMAP.md`)

- [Langfuse](https://langfuse.com/docs) · [Arize Phoenix](https://docs.arize.com/phoenix)
  — tracing for RAG pipelines, both self-hostable and free. For the per-turn structured
  logs in Phase 4d.

---

## How to use this list

You asked to use the model as a calculator, not a brain. The division that makes that
true here:

- **These links teach the concept.** Read them first; they are the input to your
  judgement, and no summary substitutes for the sbert page's diagram.
- **The spec docs state the decisions.** `docs/RERANKER.md` and `docs/GRAPH_RETRIEVAL.md`
  are the design, written against measured numbers from *this* corpus.
- **The stubs are yours to fill.** `src/rerank.py`, `src/graph_retrieval.py` and
  `eval/metrics.py` raise `NotImplementedError` on purpose. Per `AGENTS.md`, ranking
  logic and metrics are hand-written — the LLM does scaffolding, data entry and review.
- **Ask for review, not for code.** "Here is my `rerank_hits`, what breaks at pool=1?" is
  the calculator use. "Write `rerank_hits`" is not.
