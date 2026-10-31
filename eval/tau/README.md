# Jnana conversation bench (after Sierra's τ-bench)

`eval/run.py` scores retrieval one question at a time. That misses the failures users
actually hit, which happen across turns: the multi-turn filter bug where the app said
Shankara never commented on 18.66 scored a perfect `commentator-filter` 1.000 in the
single-turn harness the whole time (see `eval/README.md`, "Known gap"). This benchmark
tests whole conversations, end to end, and asks whether Jnana gets each one right
**every time**, not just on average.

It borrows three ideas from Sierra's τ-bench
([paper](https://arxiv.org/abs/2406.12045), [τ-bench](https://github.com/sierra-research/tau-bench),
[τ²-bench](https://github.com/sierra-research/tau2-bench)):

| τ-bench | here |
|---|---|
| An LLM plays a user who has a hidden instruction and reveals it bit by bit | `SimulatedUser` in `env.py`, Gemini at temperature 1.0, ends with `###STOP###` |
| The agent under test calls tools against a database | `JnanaAgent` runs the real web chat path (`app/chat.py`): conversational hybrid retrieval, then multi-turn generation |
| Reward 1 if the final database matches the expected one, else 0 | Reward 1 if every citation is grounded, the required verses are cited, and the required commentators are attributed (`grade.py`) |
| **pass^k**: probability all k runs of a task succeed | Same, in `reliability.py` |

## Run it

```bash
python src/embeddings.py                      # once: build the index
python eval/tau/run.py                        # 20 tasks x 4 trials, simulated users
python eval/tau/run.py --user scripted        # fixed follow-ups, no user LLM (cheaper)
python eval/tau/run.py --tasks t01,t06 --trials 2 --label "prompt v3"
pytest tests/test_tau_bench.py                # offline: no key, no index
```

Needs `GEMINI_API_KEY`. A full run is 80 conversations of up to 4-5 turns, so about
300 to 600 Gemini calls. On a free-tier key, start with `--tasks` and `--trials 2`.

Output: one row per run in `eval/tau/results.csv`, and every conversation with its grade
in `eval/tau/runs/<run_id>/trajectories.jsonl` (gitignored). Read the failed trajectories,
not just the score.

## What a trial is graded on

Deterministic, no LLM judge, so the grade itself does not add noise.

- **grounded**: every inline citation points at a verse (and commentator, if named) that
  was retrieved in that turn or an earlier one. Citing a passage the model never saw is a
  hallucinated source. Strict on purpose: a commentary that mentions another verse in
  passing does not make that verse citable.
- **must_cite**: each group in `expect.must_cite` has at least one verse cited. A group is
  any-of; a two-topic task has two groups.
- **attributed**: each `{verses, commentator}` in `expect.must_attribute` has a citation
  naming that commentator on one of those verses.

Diagnostics, not part of the reward:

- **retrieved**: each `must_cite` group had a verse among the retrieved sources. Retrieved
  but not cited means generation dropped it; not retrieved means no prompt change can fix it.
- **user_stopped**: the simulated user ended the chat, rather than running out of turns.
- **errors**: trials that crashed (counted as failures, reported apart so an outage does
  not look like a regression).

Citation parsing mirrors `web/src/lib/citations.ts`, so the bench reads citations the same
way the UI links them.

## pass^k, and why it is the headline

pass^1 is the success rate. pass^k is the chance that **all k** runs of a task pass. Two
agents can both have pass^1 = 0.75: one that fails at random has pass^4 ≈ 0.32, one that
always fails the same quarter of tasks has pass^4 = 0.75. A user who asks Jnana the same
question twice and gets a grounded answer once has been let down. The `flaky` line the
runner prints lists the tasks that cause the gap between pass^1 and pass^k.

`pass_hat_k` is a spec'd stub (AGENTS.md: the owner writes the metrics). Until it is
implemented, the pass^k columns are blank and everything else still runs.
`tests/test_tau_bench.py::test_pass_hat_k_matches_spec` checks it once written.

## The tasks (`tasks.jsonl`)

20 tasks in 8 categories, each written to hit a failure mode a single-turn eval cannot:

| category | what it tests |
|---|---|
| follow-up-commentator | "how does Ramanuja read *that verse*?", the 18.66 bug class |
| comparison | two commentators on one verse, in one answer or a follow-up |
| topic-switch | a new topic in turn 2 must not drag in turn 1's verse |
| verse-ref-follow-up | "what does the next verse add?" |
| sanskrit-term | diacritics (`sthitaprajña`) and transliterated terms |
| persona-practical | a personal problem, with a push for concrete advice |
| modern-question | crypto, AI and jobs: give the principle, never fake a ruling |
| vague-opening | "I feel lost": the user only says what they want when asked |

Schema per line: `id`, `category`, `max_turns`, `instruction` (what the simulated user
knows and wants; Jnana never sees it), `scripted_turns` (for `--user scripted`), and
`expect` (`must_cite`, optional `must_attribute`).

**Gold labels need the owner's review.** Most `must_cite` groups reuse
`eval/golden.jsonl` v2. A few are new and are proposals, not ground truth: 2.57/2.58
(t09), 12.19 (t15), 18.45/18.46 (t18), 6.35 (t19), 3.8 (t20), 4.8 (t08), and the
commentator attributions. The task test only checks that every label exists in the
corpus, not that it is right.

## Not covered yet

- Answer quality beyond citations (faithfulness, "never fake a verdict"). That needs an
  LLM judge, which adds its own variance; add it as a separate column, not to the reward.
- The user simulator is the same model family as the agent. τ-bench notes the simulator's
  own mistakes as a source of false failures; read failed trajectories before blaming Jnana.
