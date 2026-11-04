"""An offline probe of the retrieval half of the failure modes, against the REAL retriever.

    LOCAL_EMBED_BACKEND=hashing python -m jnana_bench.probe

Some of the tasks fail or pass for reasons that sit entirely in retrieval's metadata filters: "which
commentators does a two-commentator question return?", "does 'the next verse' move on?". The filters
(`parse_query_filters`, `resolve_filters`, `is_reference_back`) do not depend on the embedder, so they
can be measured without a model or the real index.

What this is: the first user message of each task (or both messages of a follow-up), in canonical
phrasing, sent through the product's own retrieval call, then judged by the same code graders the real
runs use. What it is NOT: a result. A simulated user will phrase things differently, the ranking inside
the filtered pool is the hashing embedder's, and nothing here says anything about generation. It is
evidence about whether the weak spots the tasks were written to probe exist in the code.
"""

from __future__ import annotations

import sys

from jnana_bench import corpus, graders, judge
from jnana_bench.domain.environment import get_tasks
from jnana_bench.report import load_expectations
from jnana_bench.synthetic import make_run

# Canonical wordings of the scripted user turns. Tasks that need semantic ranking are left out on purpose.
TURNS: dict[str, list[str]] = {
    "cmp_01": ["How do Shankara and Ramanuja each read verse 2.47, and where do they differ?"],
    "cmp_02": ["How do Prabhupada and Abhinavagupta differ in reading verse 18.66?"],
    "cmp_04": ["How do Sivananda and Ramanuja read verse 3.35 on following your own duty?"],
    "cmp_05": ["How do Shankara and Prabhupada differ on the verse that begins 'whenever there is a decline of righteousness' (chapter 4, verse 7)?"],
    "fu_01": ["What does verse 2.47 say?", "And what does Sivananda add on that verse?"],
    "fu_02": ["What does verse 6.35 say?", "And what about the next verse?"],
    "fu_03": ["What does Ramanuja say about verse 2.20?", "Does Shankara read it differently?"],
    "fu_04": ["What does verse 4.7 say?", "How does Prabhupada explain that verse?"],
    "fu_05": ["What does Ramanuja say about verse 18.66?", "And Prabhupada?"],
    "ts_01": ["What does Abhinavagupta say about verse 4.7?"],
    "ts_02": ["How does Ramanuja read verse 13.1?"],
    "ts_03": ["What does Shankara say about verse 12.3?"],
}
PLACEHOLDER_ANSWER = "(answer text is irrelevant to retrieval)"


def retrieve_turns(questions: list[str], top_k: int = 5) -> list[list[tuple[str, str]]]:
    """The (verse, commentator) pairs the product's retrieval returns for each turn, as the pipeline agent calls it."""
    retrieval = corpus.retrieval
    history: list[dict] = []
    out = []
    for question in questions:
        hits = retrieval.retrieve(
            corpus.collection(),
            retrieval.conversational_query(history, question),
            top_k,
            method="hybrid",
            question=question,
            context=retrieval.filter_context(history),
        )
        out.append([(h["meta"]["_id"], h["meta"]["commentator"]) for h in hits])
        history += [{"role": "user", "content": question}, {"role": "assistant", "content": PLACEHOLDER_ANSWER}]
    return out


def probe(task_id: str) -> dict:
    expect = load_expectations()[task_id]
    task = next(t for t in get_tasks() if t.id == task_id)
    questions = TURNS[task_id]
    per_turn = retrieve_turns(questions)
    steps = []
    for question, pairs in zip(questions, per_turn):
        steps += [("user", question), ("search", pairs), ("assistant", PLACEHOLDER_ANSWER)]
    run = make_run(task_id, steps)
    # Only the retrieval half is meaningful here, so call the graders whose verdict is decided by retrieval alone.
    with judge.disabled():
        if expect.category.value == "comparison":
            verdict = graders.grade_attribution(run, task, expect)
        elif expect.category.value == "follow_up":
            verdict = graders.grade_followup_resolution(run, task, expect)
        else:
            verdict = None
    return {"task": task_id, "category": expect.category.value, "questions": questions, "retrieved": per_turn, "verdict": verdict, "expect": expect}


RETRIEVAL_FAILURES = {"retrieval_miss", "stale_verse", "wrong_commentator"}


def retrieval_verdict(verdict) -> str:
    """The probe has no real answer text, so only the retrieval half of a grader's verdict means anything."""
    if verdict is None:
        return "(nothing to grade: the point of this task is what the retriever hands the model)"
    if verdict.status is graders.Status.FAIL and verdict.tag in RETRIEVAL_FAILURES:
        return f"FAIL [{verdict.tag}] {verdict.detail}"
    return "ok"


def retrieval_ok(result: dict) -> bool | None:
    verdict = result["verdict"]
    return None if verdict is None else retrieval_verdict(verdict) == "ok"


def describe(pairs: list[tuple[str, str]]) -> str:
    return ", ".join(f"{v.removeprefix('BG')}/{corpus.rag.commentator_name(k)[:4]}" for v, k in pairs) or "(nothing)"


def main(argv: list[str]) -> int:
    print(f"embedder: {corpus.rag.LOCAL_EMBED_BACKEND} (filters are embedder-independent; ranking inside the filtered pool is not)\n")
    for task_id in TURNS:
        result = probe(task_id)
        expect = result["expect"]
        print(f"{task_id} [{result['category']}]  wants {', '.join(expect.expected_verse_ids)}"
              + (f" by {', '.join(expect.commentators)}" if expect.commentators else ""))
        for question, pairs in zip(result["questions"], result["retrieved"]):
            print(f"    Q: {question}\n    -> {describe(pairs)}")
        print(f"    retrieval: {retrieval_verdict(result['verdict'])}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
