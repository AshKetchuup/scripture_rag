# De-slop — removing the local-LLM path and tightening the prose

Companion to `docs/PLAN.md`. This is **Track C**. It is the cheapest work in the plan
and it is scheduled in two halves on purpose:

- **C1, first.** Delete the dead local-LLM code. Do it *before* Tracks A and B, because
  both touch `src/embeddings.py` and `src/retrieval.py`, and deleting after means
  editing the same lines twice.
- **C2, last.** The comment pass over `src/retrieval.py`. Those comments get rewritten
  by the graph work anyway; tightening them now is wasted effort.

---

# Part 1 — C1: delete the local-LLM path

## 1.1 The decision, and the honest cost of it

`docs/ROADMAP.md` Phase 1 already made this call on measured grounds: **27.6s for the
fastest local model on this GPU-less laptop vs 1.76s for Gemini flash-lite.** Local
generation is not a slower option here, it is an unusable one. The code has been dead
since generation moved to Gemini.

What you give up by deleting it, stated plainly so it is a decision and not a drift:

- The "fully local, no keys" claim in `README.md` becomes false for **generation**. It
  stays true for **embeddings and the entire eval harness**, which is the half that
  matters for the retrieval work — `eval/run.py` never calls an LLM. Reword the claim;
  do not quietly drop it.
- Offline demo capability. Reinstating Ollama later is ~15 lines against an
  OpenAI-compatible endpoint. Note that in the commit message.

**Recommendation: delete Ollama entirely; keep OpenAI as the one fallback provider.**
Gemini quota is a single point of failure for a deployed demo, and the OpenAI branch is
five lines that already exist and are exercised by the same code path. Deleting both
providers is also defensible — cleaner, and the seam is easy to reopen. Deleting
*neither* is the only wrong answer.

If you keep OpenAI, `openai` stays in `requirements.txt`. If you drop it too, remove the
dependency in the same commit, or the cleanup is cosmetic.

## 1.2 Inventory — `src/embeddings.py`

Every site, with line numbers as of this writing:

| lines | what | action |
|---|---|---|
| 6–22 | module docstring: the "fully local + Ollama setup" section | rewrite: fastembed embeddings, Gemini generation, `hashing` for firewalled boxes |
| 88–89 | `CHAT_PROVIDER` default `"ollama"`, `OLLAMA_BASE_URL` | default to `gemini`; delete the base URL |
| 93–96 | `ollama`/`openai` entries in the embedding + chat model defaults | drop `ollama`; keep `openai` only if you kept the provider |
| 101 | `CHAT_MODEL` fallback `"llama3.1"` | → `gemini-flash-lite-latest` |
| 127, 136–137 | per-provider batch size and char caps | collapse to the two providers that remain |
| 209–216 | `openai_compatible_client()` — its only reason to be parameterised is Ollama | if OpenAI stays: inline the client, drop the `provider` argument. If not: delete |
| 299, 414 | section headers naming Ollama | reword |
| 345–351 | `embed_texts` ollama/openai branch | delete; `EMBEDDING_PROVIDER` collapses to local-only, and `LOCAL_EMBED_BACKEND` becomes the only embedding knob |
| 447–448, 523–524 | "ollama + openai are both OpenAI-compatible" in `generate_answer` / `generate_chat_answer_stream` | reword or delete with the branch |
| 534–540 | `require_generation_key()` ollama early-return | delete the branch |
| ~560 | `main()`'s "run Ollama (`ollama serve`…)" fallback message | → "set `GEMINI_API_KEY` in `.env`" |

**The `EMBEDDING_PROVIDER` collapse is the biggest simplification available.** It has
three values today; two are dead. Once gone, `LOCAL_EMBED_BACKEND`
(`fastembed | sentence-transformers | hashing`) is the only embedding switch, and
`EMBEDDING_DIMENSIONS`, `MAX_EMBED_CHARS_BY_PROVIDER` and
`EMBEDDING_BATCH_SIZE_BY_PROVIDER` all lose their per-provider dicts. Do this as its own
commit — it touches the ingest path, so re-run `python eval/run.py --method hybrid` after
and confirm recall@5 is **unchanged at 0.4417**. A pure deletion that moves the metric
means it was not a pure deletion.

## 1.3 Inventory — everything else

| file | what | action |
|---|---|---|
| `README.md` | Ollama in prerequisites, `.env` sample, "make sure Ollama is running", Notes | rewrite the run steps around Gemini; the `hashing` offline note stays |
| `.env.example` | `LLM_PROVIDER=ollama`, `LLM_MODEL=llama3.1`, `OLLAMA_BASE_URL`, commented ollama-embedding lines | replace with the Gemini block; `LLM_MODEL=gemini-flash-lite-latest` |
| `AGENTS.md` | "Ollama still works offline" in Architecture | reword to match |
| `docs/ROADMAP.md` | Phase 1 item 6 ("keep the local path viable") | delete the item, keep the measurement table — that table is the evidence for the decision |
| `requirements.txt` | `openai` | remove only if you dropped the provider |

## 1.4 Two more dead things while you are here

- **`scripts/_build_index_tmp.py`** — its own docstring says "TEMPORARY … Delete when
  finished." `scripts/build_index.py` supersedes it. Delete.
- **`app/ui.py` (Streamlit)** — `README.md` calls it "throwaway debug UI" and `web/` is
  the real front end. It is 54 lines and pulls `streamlit` (a heavy dependency) into
  `requirements.txt` and therefore into CI and the image. **Recommend deleting it and
  the dependency.** Counter-argument, if you want one: it is the fastest way to poke the
  pipeline without Node. If you keep it, say so in `README.md` and stop calling it
  throwaway.

---

# Part 2 — C2: the comment pass

## 2.1 What the problem actually is

Measured prose ratio (comment + docstring lines / total non-blank):

| file | code | comments | docstrings | prose |
|---|---|---|---|---|
| `src/retrieval.py` | 233 | 33 | 109 | **38%** |
| `app/ratelimit.py` | 42 | 3 | 18 | 33% |
| `scripts/parajnana.py` | 182 | 15 | 61 | 29% |
| `src/embeddings.py` | 356 | 63 | 44 | 23% |
| `eval/run.py` | 226 | 6 | 31 | 14% |

`eval/metrics.py` is 78% prose **by design** — the docstrings are the specs you are
implementing against. Leave it alone. The same goes for `src/graph_retrieval.py` and
`src/rerank.py`.

The real issue is not the ratio. It is that several comments are **incident reports**:
they narrate the bug that was found, how it was diagnosed, and what the old code did.
That is valuable and it should exist — in `docs/`, where it is searchable and does not
have to be re-read every time you scroll past the function.

## 2.2 The rule

> A comment explains **why this code is the way it is**, in at most three lines. If it
> needs more, the reasoning belongs in `docs/` and the comment becomes one line plus a
> pointer.

Corollaries:

- **Never describe what the old code did.** `git log` and the docs hold that. A comment
  saying "the old version broke out of a length-sorted loop, which made the winner depend
  on…" is explaining a file that no longer exists.
- **Keep every measured number.** `0.2875 → 0.3833`, `3576/3576 chunks`, `~8 GB RSS at
  batch 256` — these are the load-bearing content. A comment that is only prose is a
  candidate for deletion; a comment carrying a measurement almost never is.
- **Docstrings state the contract**, not the war story: what goes in, what comes out,
  what the caller must not assume.

## 2.3 Worked example

The `last_commentator()` docstring in `src/retrieval.py` today:

```
Ranks candidates by (position, alias length): position first so the most recent
mention wins, alias length as the tie-break so "abhinavagupta" beats the
"abhinav" that starts at the same offset. The old version broke out of a
length-sorted loop, which made the winner depend on how long the alias was
rather than where it appeared — arbitrary the moment a query named two people.
```

Tightened — contract kept, archaeology dropped:

```
Ranks by (position, alias length): the most recent mention wins, with length as
the tie-break so "abhinavagupta" beats "abhinav" at the same offset.
```

## 2.4 The list, in order of payoff

| location | lines | why |
|---|---|---|
| `src/retrieval.py` 195–205 | 11 | the `ANAPHOR_RE` / pronoun-inheritance essay — three bugs narrated in sequence. Keep two lines and the measured ratio; the rest is a `docs/` section |
| `src/embeddings.py` 103–114 | 12 | the bge asymmetric-prefix note. The e5/nomic table is genuinely useful reference — but it is *reference*, and `docs/GRAPH_RETRIEVAL.md` §3.1b already holds the measured version. Cut to the rule plus the numbers |
| `src/retrieval.py` `resolve_filters` docstring | ~14 | three paragraphs of bug history. The contract is two sentences; the history is already written up in `eval/README.md` |
| `src/embeddings.py` 41–46 | 6 | `load_dotenv(override=…)`. Two lines: local `.env` wins, production env vars win, `APP_ENV` flips it |
| `src/retrieval.py` `retrieve_hybrid` docstring | ~18 | the `query` / `question` / `context` distinction is real and must stay. The narrative of why it was added can go |
| `scripts/parajnana.py` `select_passages` | ~18 | the tier model needs its explanation. Trim the justification paragraphs, keep the tier table |

**Where the deleted prose goes:** add a `## Field notes` section to `docs/ROADMAP.md`, or
a `docs/BUGS.md`, for the three multi-turn filter bugs. They are the best evidence in the
repo that you debug from measurement rather than vibes — do not delete that, relocate it.

## 2.4b One thing to add, not remove

`src/retrieval.py` and `src/embeddings.py` have no module-level "read this first" map.
A six-line header at the top of `src/retrieval.py` naming the four stages (parse filters
→ dense leg → sparse leg → fuse) would save more reading time than every comment you are
about to delete.

---

# Part 3 — Acceptance

- `grep -ri ollama --include='*.py' --include='*.md' --include='*.example' .` returns
  nothing outside `docs/ROADMAP.md`'s measurement table and this file.
- `python eval/run.py --method hybrid --k 5` still reports **recall@5 0.4417 / MRR
  0.4396**. Unchanged, to four decimal places. Cleanup that moves a metric is a
  behaviour change wearing a cleanup's clothes.
- `python -m compileall -q src app scripts eval` passes; CI green.
- `README.md` run steps work start to finish on a machine that has never had Ollama.
- No comment block over ~5 lines outside `eval/metrics.py`, `src/graph_retrieval.py` and
  `src/rerank.py`.
