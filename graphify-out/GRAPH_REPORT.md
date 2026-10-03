# Graph Report - scripture_rag  (2026-10-02)

## Corpus Check
- Corpus is ~31,678 words - fits in a single context window. You may not need a graph.

## Summary
- 392 nodes · 587 edges · 20 communities (14 shown, 6 thin omitted)
- Extraction: 98% EXTRACTED · 2% INFERRED · 0% AMBIGUOUS · INFERRED: 13 edges (avg confidence: 0.78)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Hybrid Retrieval (BM25)
- Web Lint Deps
- FastAPI Endpoints
- Embeddings Pipeline
- Next.js Pages
- Eval Metrics
- Streamlit UI & Eval Runner
- Architecture & Deployment
- Planning Docs
- TS Config
- Parajnana CLI
- Windowed Retrieval
- Rate Limiting
- Next.js Config
- Railway Config
- Graph & Filter Specs
- PostCSS Config
- Golden Set & Metrics
- Project Root

## God Nodes (most connected - your core abstractions)
1. `compilerOptions` - 16 edges
2. `main()` - 15 edges
3. `Document` - 10 edges
4. `retrieve_hybrid()` - 10 edges
5. `ask()` - 8 edges
6. `get_bm25_index()` - 8 edges
7. `retrieve_hits()` - 7 edges
8. `embed_texts()` - 7 edges
9. `main()` - 7 edges
10. `sparse_candidates()` - 7 edges

## Surprising Connections (you probably didn't know these)
- `get_retriever()` --indirect_call--> `retrieve_hybrid()`  [INFERRED]
  eval/run.py → src/retrieval.py
- `get_retriever()` --indirect_call--> `retrieve_graph()`  [INFERRED]
  eval/run.py → src/graph_retrieval.py
- `Diacritic folding in tokenizer` --conceptually_related_to--> `Hybrid retrieval (dense + BM25 + RRF)`  [EXTRACTED]
  docs/GRAPH_RETRIEVAL.md → AGENTS.md
- `Cross-encoder reranker` --conceptually_related_to--> `Hybrid retrieval (dense + BM25 + RRF)`  [EXTRACTED]
  docs/RERANKER.md → AGENTS.md
- `Gemini generation (non-reasoning flash-lite)` --rationale_for--> `Delete local-LLM (Ollama) path`  [EXTRACTED]
  AGENTS.md → docs/CLEANUP.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **PLAN tracks: reranker, graph, cleanup** — docs_plan, docs_reranker, docs_graph_retrieval, docs_cleanup [EXTRACTED 1.00]
- **Baseline RAG flow** — agents_bhagavad_gita_corpus, agents_local_embeddings, agents_chroma_store, agents_gemini_generation [EXTRACTED 0.95]

## Communities (20 total, 6 thin omitted)

### Community 0 - "Hybrid Retrieval (BM25)"
Cohesion: 0.06
Nodes (19): condense_retrieval_query(), Document, conversational_query(), dense_candidates(), documents_from_collection(), filter_context(), fold_diacritics(), get_bm25_index() (+11 more)

### Community 1 - "Web Lint Deps"
Cohesion: 0.04
Nodes (40): eslint, eslint-config-next, @eslint/eslintrc, postcss, react-dom, tailwindcss, @types/node, @types/react (+32 more)

### Community 2 - "FastAPI Endpoints"
Cohesion: 0.08
Nodes (20): ask(), AskRequest, AskResponse, get_collection(), health(), lifespan(), Source, warm_up() (+12 more)

### Community 3 - "Embeddings Pipeline"
Cohesion: 0.08
Nodes (20): build_chat_messages(), build_user_prompt(), commentator_name(), embed_query(), embed_texts(), field_value_to_text(), format_context(), gemini_client() (+12 more)

### Community 4 - "Next.js Pages"
Cohesion: 0.10
Nodes (28): react, AskPage(), AskWithSeed(), Home(), BackendStatus(), Chat(), OPENERS, PERSPECTIVE_COUNTS (+20 more)

### Community 5 - "Eval Metrics"
Cohesion: 0.11
Nodes (15): dedupe_to_verses(), filter_outcome(), first_hit_rank(), leg_attribution(), recall_at_k(), reciprocal_rank(), append_row(), attempt() (+7 more)

### Community 6 - "Streamlit UI & Eval Runner"
Cohesion: 0.10
Nodes (3): load_collection(), latest_row(), main()

### Community 7 - "Architecture & Deployment"
Cohesion: 0.10
Nodes (12): Baseline RAG pipeline (load, chunk, embed, Chroma, retrieve, generate), Bhagavad Gita corpus (719 verses, 5 English commentators), Chroma vector store, Hybrid retrieval (dense + BM25 + RRF), Local embeddings (bge-base-en-v1.5 via fastembed), Railway two-service deployment, Diacritic folding in tokenizer, Bi-encoder (+4 more)

### Community 9 - "TS Config"
Cohesion: 0.11
Nodes (18): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+10 more)

### Community 10 - "Parajnana CLI"
Cohesion: 0.16
Nodes (5): load_collection(), main(), print_help(), render_sources(), select_passages()

### Community 11 - "Windowed Retrieval"
Cohesion: 0.19
Nodes (7): bge_tokenizer(), collapse_to_parents(), dense_parent_candidates(), get_window_collection(), index_windows(), retrieve_windowed(), split_into_windows()

### Community 12 - "Rate Limiting"
Cohesion: 0.25
Nodes (4): check(), client_key(), is_limited(), middleware()

### Community 13 - "Next.js Config"
Cohesion: 0.24
Nodes (7): next, nextConfig, body, display, metadata, RootLayout(), Header()

### Community 14 - "Railway Config"
Cohesion: 0.50
Nodes (3): build, builder, $schema

## Knowledge Gaps
- **72 isolated node(s):** `scripture-rag`, `$schema`, `builder`, `__filename`, `__dirname` (+67 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 195 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Baseline RAG pipeline (load, chunk, embed, Chroma, retrieve, generate)` connect `Architecture & Deployment` to `Embeddings Pipeline`?**
  _High betweenness centrality (0.032) - this node is a cross-community bridge._
- **Why does `react` connect `Next.js Pages` to `Web Lint Deps`?**
  _High betweenness centrality (0.018) - this node is a cross-community bridge._
- **Why does `next` connect `Next.js Config` to `Web Lint Deps`, `Next.js Pages`?**
  _High betweenness centrality (0.016) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `main()` (e.g. with `filter_outcome()` and `first_hit_rank()`) actually correct?**
  _`main()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `scripture-rag`, `$schema`, `builder` to the rest of the system?**
  _72 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Hybrid Retrieval (BM25)` be split into smaller, more focused modules?**
  _Cohesion score 0.06363636363636363 - nodes in this community are weakly interconnected._
- **Should `Web Lint Deps` be split into smaller, more focused modules?**
  _Cohesion score 0.044444444444444446 - nodes in this community are weakly interconnected._