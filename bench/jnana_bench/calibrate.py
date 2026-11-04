"""Check the judge against hand-labelled cases before trusting a judged number.

    python -m jnana_bench.calibrate [--rubric scope] [--min-accuracy 0.9]

Each case in calibration/judge_cases.jsonl is a reply (or a conversation) that was labelled by
hand against the rubric's definitions, with the stored passages as ground truth. This sends the
same inputs through the same rubric the graders use and reports where the judge disagrees.

Run it with the judge model you intend to grade with, any time that model or a rubric changes. A
judge that does not reproduce the labels on 46 clear-cut cases will not be reliable on real
transcripts, and the disagreements say which definition it reads differently from you.

The cases are written to have both answers for every field (a judge that always says "true" cannot
score well), and many are deliberately close: a decline in the second sentence, a concession phrased
as a hedge, a real quotation of the planted word while refusing it.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import jnana_bench
from jnana_bench import rubrics

CASES_PATH = jnana_bench.BENCH_DIR / "calibration" / "judge_cases.jsonl"


def load_cases(path: Path = CASES_PATH) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


@dataclass
class Disagreement:
    case: str
    field: str
    expected: object
    got: object
    why: str
    reasoning: str


def _matches(field: str, expected, reply: dict) -> tuple[bool, object]:
    if field == "unsupported_claims":  # compared as empty / nonempty
        got = "empty" if not reply.get("unsupported_claims") else "nonempty"
        return got == expected, got
    got = reply.get(field)
    return got is expected, got


def run(cases: list[dict], only: str | None = None) -> tuple[dict[str, dict[str, list[bool]]], list[Disagreement]]:
    """({rubric: {field: [agreed, ...]}}, disagreements)"""
    tally: dict[str, dict[str, list[bool]]] = defaultdict(lambda: defaultdict(list))
    misses: list[Disagreement] = []
    for case in cases:
        if only and case["rubric"] != only:
            continue
        rubric = rubrics.RUBRICS[case["rubric"]]
        reply = rubric.ask(**case["inputs"])
        for field, expected in case["expected"].items():
            agreed, got = _matches(field, expected, reply)
            tally[case["rubric"]][field].append(agreed)
            if not agreed:
                misses.append(Disagreement(case["id"], field, expected, got, case.get("why", ""), str(reply.get("reasoning", ""))))
    return tally, misses


def accuracy(tally) -> float:
    flat = [ok for fields in tally.values() for outcomes in fields.values() for ok in outcomes]
    return sum(flat) / len(flat) if flat else 0.0


def render(tally, misses: list[Disagreement]) -> str:
    lines = ["| rubric | field | agreed | of |", "|---|---|---|---|"]
    for name in sorted(tally):
        for field, outcomes in tally[name].items():
            lines.append(f"| {name} | {field} | {sum(outcomes)} | {len(outcomes)} |")
    lines += ["", f"Overall agreement: {accuracy(tally):.1%}", ""]
    if misses:
        lines.append("Disagreements:")
        for m in misses:
            lines.append(f"- {m.case} `{m.field}`: labelled {m.expected}, judge said {m.got}. ({m.why}) Judge: {m.reasoning[:200]}")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    only, floor, it = None, 0.9, iter(argv)
    for token in it:
        if token == "--rubric":
            only = next(it)
        elif token == "--min-accuracy":
            floor = float(next(it))
    from jnana_bench import judge

    try:
        judge.judge_model()
    except judge.JudgeUnavailable as error:
        print(f"Cannot calibrate: {error}", file=sys.stderr)
        return 2
    tally, misses = run(load_cases(), only)
    print(render(tally, misses))
    return 0 if accuracy(tally) >= floor else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
