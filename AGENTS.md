# AGENTS.md — scripture-rag

Personal project (NOT FundApps work). A retrieval-augmented chatbot over the
Bhagavad Gita. Part of a larger 3-month AI-engineering plan (Notion roadmap link
at the bottom). This file is the handoff context for any fresh session.

## Status
**Week 1 (baseline RAG) DONE:** load → chunk → embed (local) → Chroma → retrieve →
generate. Runnable via CLI, FastAPI, and Streamlit. **Next: Week 2 = evaluation harness.**

## Architecture
- **Corpus:** `data/raw/*.json` — 719 Gita verses (vedicscriptures format, ~20
  commentators each). We use the **5 English commentaries**: `raman, sankar,
  prabhu, abhinav, siva`.
- **Chunking:** one Document per `(verse, commentator)`; id `"BG2.47::raman"`;
  metadata = `source, commentator, _id, chapter, verse`.
- **Embeddings:** LOCAL (no API). fastembed + `BAAI/bge-base-en-v1.5` default.
  `LOCAL_EMBED_BACKEND` = `fastembed` | `sentence-transformers` | `hashing`.
- **Store:** Chroma (persistent, `data/processed/chroma`, cosine).
- **Generation:** LOCAL via **Ollama** (`llama3.1`) by default — `ollama pull llama3.1`.
  OpenAI/Gemini optional. Config via `.env`.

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
boilerplate, ingestion glue, data munging. Do NOT write the Week-2 metric functions
for them — guide instead.

## Next — Week 2 (eval harness)
- `eval/golden.jsonl`: `{id, question, expected_verse_ids, theme}` (~40 → 150)
- `recall@k` + `MRR` by hand (dedupe to unique verse ids — 5 chunks/verse)
- runner → `eval/results.csv` with config labels → **baseline**
- Read: hamel.dev/blog · docs.ragas.io

## Roadmap
Notion "Roadmap: Skills, Not Slop": https://app.notion.com/p/d627f148cc65410e8c85928dcaa13ea2
