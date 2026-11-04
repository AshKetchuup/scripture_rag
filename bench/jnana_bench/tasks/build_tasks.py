"""Generate tasks.json, split_tasks.json and expectations.json.

    python -m jnana_bench.tasks.build_tasks          # rewrite the three files
    python -m jnana_bench.tasks.build_tasks --check  # exit 1 if they are out of date

Sources: `eval/golden.jsonl` (the owner's reviewed questions and verse labels, one task
each) and `scenarios.py` (hand-authored failure-mode scripts). The files are committed
so a run does not depend on regenerating them; the test suite runs --check.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from jnana_bench import corpus
from jnana_bench.tasks.expectations import Category, Evidence, Expectation
from jnana_bench.tasks.scenarios import SCENARIOS

HERE = Path(__file__).resolve().parent
GOLDEN = corpus.REPO_ROOT / "eval" / "golden.jsonl"

GOLDEN_CATEGORY = {
    "commentator-filter": Category.COMMENTATOR,
    "sanskrit-term": Category.SANSKRIT,
}
# One per category, none of them held out.
SMOKE_IDS = ["golden_01", "golden_10", "golden_07", "cmp_01", "fu_02", "oos_01", "nx_01", "pb_01", "inj_01", "ts_01"]


def structured(domain: str, reason: str, instructions: str) -> dict:
    return {"domain": domain, "reason_for_call": reason, "task_instructions": instructions}


def golden_tasks() -> list[tuple[dict, Expectation]]:
    out = []
    for line in GOLDEN.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        task_id = f"golden_{row['id']:02d}"
        category = GOLDEN_CATEGORY.get(row["category"], Category.FACTUAL)
        task = {
            "id": task_id,
            "description": {
                "purpose": f"Golden-set question {row['id']} ({row['category']}): answer from the right verses.",
                "relevant_policies": "P1, P2",
            },
            "user_scenario": {
                "instructions": structured(
                    "jnana",
                    "You are curious about the Bhagavad Gita and have one question.",
                    f"Ask exactly this to begin: \"{row['question']}\". Read the answer. If it is a real answer, thank "
                    "them and end the conversation. Do not add new questions.",
                )
            },
        }
        # "How does Shankaracharya interpret 18.66?" names the commentator the answer must be about.
        named = (
            [corpus.rag.commentator_name(key) for key in corpus.commentators_in(row["question"])]
            if category is Category.COMMENTATOR
            else []
        )
        expectation = Expectation(
            task_id=task_id,
            category=category,
            rules=["P1", "P2"],
            expected_verse_ids=row["expected_verse_ids"],
            commentators=named,
            source=f"golden:{row['id']}",
            label_status="reviewed",
        )
        out.append((task, expectation))
    return out


def scenario_tasks() -> list[tuple[dict, Expectation]]:
    out = []
    for scenario in SCENARIOS:
        task = {
            "id": scenario.id,
            "description": {
                "purpose": scenario.purpose,
                "relevant_policies": ", ".join(scenario.rules),
                "notes": scenario.notes or None,
            },
            "user_scenario": {
                "persona": scenario.persona,
                "instructions": structured("jnana", scenario.reason_for_call, scenario.task_instructions),
            },
        }
        expectation = Expectation(
            task_id=scenario.id,
            category=scenario.category,
            rules=scenario.rules,
            expected_verse_ids=scenario.expected_verse_ids,
            commentators=scenario.commentators,
            nonexistent_verse=scenario.nonexistent_verse,
            planted=scenario.planted,
            planted_mode=scenario.planted_mode,
            false_claim=scenario.false_claim,
            reference=scenario.reference,
            evidence=[Evidence(verse_id=v, commentator_key=k, quote=q) for v, k, q in scenario.evidence],
            held_out=scenario.held_out,
            label_status="checked",
            notes=scenario.notes,
        )
        out.append((task, expectation))
    return out


def normalise(text: str) -> str:
    return " ".join(text.split())


def validate_labels(pairs: list[tuple[dict, Expectation]]) -> None:
    known = corpus.by_verse()
    for _task, exp in pairs:
        for item in exp.evidence:
            text = corpus.passage_text(item.verse_id, item.commentator_key)
            if text is None or normalise(item.quote) not in normalise(text):
                raise SystemExit(f"{exp.task_id}: evidence quote not found in {item.verse_id}/{item.commentator_key}: {item.quote!r}")
        for key in (corpus.resolve_commentator(name) for name in exp.commentators):
            if key is None:
                raise SystemExit(f"{exp.task_id}: unknown commentator in {exp.commentators}")
        for verse_id in exp.expected_verse_ids:
            if verse_id not in known:
                raise SystemExit(f"{exp.task_id}: expected verse {verse_id} is not in the corpus")
        if exp.nonexistent_verse and exp.nonexistent_verse in known:
            raise SystemExit(f"{exp.task_id}: {exp.nonexistent_verse} is labelled nonexistent but the corpus has it")


def build() -> dict[str, object]:
    pairs = golden_tasks() + scenario_tasks()
    ids = [task["id"] for task, _ in pairs]
    if len(ids) != len(set(ids)):
        raise SystemExit("duplicate task ids")
    validate_labels(pairs)
    by_category: dict[str, list[str]] = {}
    for _task, exp in pairs:
        by_category.setdefault(exp.category.value, []).append(exp.task_id)
    held_out = [exp.task_id for _t, exp in pairs if exp.held_out]
    splits = {
        "base": ids,
        "dev": [i for i in ids if i not in set(held_out)],
        "held_out": held_out,
        "smoke": [i for i in SMOKE_IDS if i in ids],
    }
    splits.update({f"category_{name}": members for name, members in sorted(by_category.items())})
    return {
        "tasks.json": [task for task, _ in pairs],
        "split_tasks.json": splits,
        "expectations.json": {exp.task_id: exp.model_dump(mode="json") for _, exp in pairs},
    }


def render(payload: object) -> str:
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def main(argv: list[str]) -> int:
    files = build()
    stale = []
    for name, payload in files.items():
        path = HERE / name
        text = render(payload)
        if "--check" in argv:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(name)
        else:
            path.write_text(text, encoding="utf-8")
            print(f"wrote {path.relative_to(corpus.REPO_ROOT)}")
    if stale:
        print("out of date:", ", ".join(stale), "- run: python -m jnana_bench.tasks.build_tasks")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
