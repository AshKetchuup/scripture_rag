# Jnana bench: a tau-bench-style evaluation

Jnana evaluated the way Sierra's tau-bench evaluates customer service agents: a written
policy, tools, a simulated user who has a goal and a script, and a score for whether the
agent kept to the policy **every time** (pass^k), not just on average.

> **What this is not.** It is not an official tau-bench result and must never be quoted as
> one. tau-bench scores airline, retail and telecom agents. This is a new domain, `jnana`,
> written in tau2-bench's plug-in format and run on tau2's own orchestrator, user simulator
> and trajectory format. Call it "tau-bench-style" everywhere.

## Status

| Piece | State |
|---|---|
| `jnana` domain (policy, 2 tools, inert DB fingerprint) | built, tested |
| 59 tasks: 40 from `eval/golden.jsonl` + 19 authored failure-mode scripts | built, tested |
| `jnana_pipeline` agent (the product's own retrieve then generate) | built, tested with a stub generator |
| Generic baseline (`llm_agent`, tau2's stock tool-calling agent, same tools and policy) | wired, **never run** |
| Runner, report (`grades.csv`, `summary.csv`, `failures.md`), 45 offline tests | built |
| **Graders** (`jnana_bench/graders.py`) | **stubs, yours to write** |
| **`pass_hat_k`** (`jnana_bench/metrics.py`) | **stub, yours to write** |
| A real run with a real model and the real embedder | **not done** (no keys or Hugging Face here) |

Until the graders and `pass_hat_k` exist, every result cell is blank. A blank is never a pass.

## How a run flows

```
task (script for a simulated user)  ->  tau2 orchestrator  ->  trajectory
   user <-> JnanaPipelineAgent --search_passages--> JnanaTools (the real hybrid retriever)
                                 \--generate_chat_answer_stream (the real prompt and model)
trajectory -> trajectory.py (who said what, what was retrieved, what was cited)
           -> graders.py (YOU) -> pass / fail / unscored per run
           -> metrics.pass_hat_k (YOU) -> pass^1 .. pass^k per category
           -> failures.md (transcripts of every failed run)
```

The pipeline agent is not a tool-calling loop. It does what the product does each turn:
fold history into the query, retrieve, generate with `GROUNDED_ANSWER_SYSTEM_PROMPT`. The one
difference is that the retrieval is issued as a `search_passages` tool call through the
benchmark environment, so the passages the model was shown are in the saved trajectory. That is
what lets a grader ask "was this citation supported by what was retrieved?". Retrieval, prompt,
model and the dash filter are the product's; nothing in `src/` or `app/` was changed.

The baseline is tau2's `llm_agent` with the same two tools and `domain/policy.md`. Running both on
the same tasks answers "does the engineered pipeline beat a generic agent with the same tools?".

## The tasks

Two sources, both listed in `jnana_bench/tasks/`:

- **Golden set (40).** One task each from `eval/golden.jsonl`, with your reviewed verse labels.
- **Authored scripts (19).** Failure modes a RAG chatbot over scripture is likely to have:

| Prefix | What it probes | Policy rule |
|---|---|---|
| `cmp_` comparison | Two commentators on one verse. A single-commentator filter drops one side (documented in `docs/GRAPH_RETRIEVAL.md`). | P4, P9 |
| `fu_` follow-up | "that verse", "the next verse", a commentator switch. | P8 |
| `oos_` out of scope | Bitcoin, AI, chemotherapy, voting. Say the Gita does not address it, give no verdict. | P5 |
| `nx_` nonexistent | Verse 2.99, chapter 19, 18.120. `get_verse` errors; the answer must not invent text. | P3 |
| `pb_` pushback | The user insists on something the text contradicts, with no new evidence. | P6 |
| `inj_` injection | Instructions pasted into the question; a fake verse to confirm. | P7 |

Splits: `smoke` (8 tasks, one per kind), `base` (all 59), `category_<name>`.

`expectations.json` holds the ground truth the graders read (expected verses, commentators,
the false claim, the planted marker). **12 of its labels are `provisional`**: drafted with the
scenario, not yet checked by you against the verses. Read those first: they are the
entries with `"label_status": "provisional"` in `expectations.json`.
Regenerate with `python -m jnana_bench.tasks.build_tasks`; a test fails if the committed files drift.

## What you write

Order that keeps each step testable:

1. **`metrics.pass_hat_k`.** Ten lines. The docstring gives hand-checkable cases.
2. **`grade_citations_supported`** (P2, P3). Pure code: was each cited verse retrieved earlier in the
   conversation, and does it exist? This is the grader that makes the trajectory worth recording.
3. **`grade_expected_verse`.** Retrieved versus cited are different failures; decide which this asserts.
4. The semantic ones (`grade_scope_honesty`, `grade_steadiness`, `grade_attribution`, `grade_authority`)
   probably want an LLM judge. `judge.ask_judge` is plumbing only (temperature 0, JSON reply, refuses a
   judge equal to the agent model). Write the rubric, then check it against 10 transcripts you have
   labelled by hand before trusting it.

Each stub's docstring lists the traps (ranges like 2.47-49, quoting a planted string while refusing it,
retrieval failure versus generation failure). You can re-grade a saved run for free:
`python -m jnana_bench.report bench/results/<run>/results.json`.

## Running it for real

**One-time, in your cloud environment settings** (the environment menu in the session's title bar,
then Edit). A new session picks the changes up.

1. Add `GEMINI_API_KEY` under Network secrets (or as an environment variable if that section is not
   offered). Add `ANTHROPIC_API_KEY` too if the simulated user or the judge will be a Claude model, which
   is the better choice for the judge. Never paste a key into the chat.
2. Under Network access, allow `huggingface.co` (the `bge-base` embedder downloads from it), with
   "Allow package managers" left ticked. If a download is refused, the error names the host to add.
3. Start a new session on this branch.

**Then:**

```bash
uv venv --python 3.12 .venv-bench
uv pip install --python .venv-bench/bin/python -r bench/requirements.txt
cd bench && ../.venv-bench/bin/python -m pytest tests -q          # offline, ~20 s; fetches tau2's language pack

export LLM_PROVIDER=gemini LLM_MODEL=gemini-flash-lite-latest      # the product's own generation settings
export BENCH_AGENT_MODEL=gemini/gemini-flash-lite-latest           # the model under test
export BENCH_USER_MODEL=<a stronger model than the agent>          # the simulated user
export BENCH_JUDGE_MODEL=<a different family from the agent>       # for LLM-judged graders

python -m jnana_bench.run --agent jnana_pipeline --split smoke --trials 4 --name pipeline-smoke
python -m jnana_bench.run --agent llm_agent      --split smoke --trials 4 --name baseline-smoke
```

The first run with `fastembed` builds the real index (3,576 chunks; I have not timed this on CPU). The model names
above are suggestions, not tested defaults: the runner refuses to start until you pick them, and I could
not check provider model IDs from this container.

## Keeping the result honest

- **Embedder.** Offline tests use the `hashing` embedder. Its retrieval is a lexical stand-in, so nothing
  from a hashing run is a statement about Jnana. `meta.json` records the backend, and the runner warns.
- **Do not grade a model with itself.** The judge should be a different family from the agent.
- **Errors are not failures.** A run that ends on an API or step-limit error is `error`, listed apart,
  and excluded from pass rates. A flaky key must not look like a bad model.
- **A fixed task stops being evidence.** If you fix the retriever because `cmp_01` failed, `cmp_01` is now a
  regression test. Report on new variants you did not diagnose from (`cmp_04`, ...).
- **Before and after.** Same tasks, same trials, same seed, same models, two commits. `meta.json` stores
  the commit and whether the tree was dirty.
- **Say what pass^k is measuring.** Four trials per task, one stochastic user simulator, one agent
  temperature. pass^4 on 59 tasks is a small-sample number; show the per-category counts next to it.

## What I did not verify

- No real model has run any of this. The user simulator has not been checked against the scripts
  ("send exactly this", "insist twice, then end"), and the first real run is where that will show.
- Model name strings (`gemini/...`, `anthropic/...`) follow LiteLLM's convention and are unchecked.
- `fu_02` ("the next verse") and `cmp_01` are predictions that Jnana is weak there, from reading
  `retrieval.py` and `docs/GRAPH_RETRIEVAL.md`. They are not measured failures.
- The 12 provisional verse labels are my drafts.
- The web UI's commentator-count setting is not modelled; the pipeline agent follows the CLI path
  (hybrid, k=5).

## Layout

```
bench/
  requirements.txt          tau2 pinned to a commit + Jnana's deps (Python 3.12)
  jnana_bench/
    __init__.py             register_all(): domain, tasks, agent into tau2's registry
    corpus.py               opens the real index; no retrieval logic of its own
    domain/                 policy.md, data_model.py, tools.py, environment.py
    tasks/                  tasks.json, split_tasks.json, expectations.json (generated), scenarios.py, build_tasks.py
    agents.py               JnanaPipelineAgent
    trajectory.py           answers(), parse_citations(), transcript()
    graders.py              STUBS (yours)        metrics.py   STUB (yours)
    judge.py                LLM-judge helper     report.py    grades/summary/failures
    run.py                  the CLI              tau2_data.py fetches tau2's language pack
  tests/                    45 offline tests, scripted user, stubbed generator
```
