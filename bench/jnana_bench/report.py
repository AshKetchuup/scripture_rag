"""Turn a finished run into the files you read: grades.csv, summary.csv, failures.md.

    python -m jnana_bench.report results/<run>/results.json

Re-runnable on a saved run, so editing a grader never costs another API call.

A cell is BLANK, not 0, when it cannot be computed yet (a grader or `pass_hat_k` is not
written). A blank must never be read as a zero or a pass.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

from tau2.data_model.simulation import Results

from jnana_bench import graders, metrics
from jnana_bench.tasks.expectations import Expectation
from jnana_bench.trajectory import transcript

TASKS_DIR = Path(__file__).resolve().parent / "tasks"


def load_expectations() -> dict[str, Expectation]:
    raw = json.loads((TASKS_DIR / "expectations.json").read_text(encoding="utf-8"))
    return {task_id: Expectation.model_validate(item) for task_id, item in raw.items()}


def _rate(values: list[bool]) -> str:
    return f"{sum(values) / len(values):.4f}" if values else ""


def _pass_hat(outcomes: dict[str, list[bool]], k: int) -> str:
    if not outcomes:
        return ""
    try:
        return f"{metrics.pass_hat_k(outcomes, k):.4f}"
    except NotImplementedError:
        return ""


def grade_all(results: Results, expectations: dict[str, Expectation]) -> list[tuple[object, graders.RunOutcome]]:
    tasks = {task.id: task for task in results.tasks}
    return [
        (sim, graders.grade_run(sim, tasks[sim.task_id], expectations[sim.task_id]))
        for sim in results.simulations
    ]

def write_reports(results: Results, out_dir: Path, meta: dict | None = None) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    expectations = load_expectations()
    graded = grade_all(results, expectations)
    trials = results.info.num_trials

    # ---- grades.csv: one row per run -----------------------------------------------------
    grader_names = sorted({v.grader for _, outcome in graded for v in outcome.verdicts})
    grades_path = out_dir / "grades.csv"
    with grades_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["task_id", "category", "trial", "status", "native_reward", "termination", *grader_names, "detail"])
        for sim, outcome in graded:
            by_grader = {v.grader: v.status.value for v in outcome.verdicts}
            native = sim.reward_info.reward if sim.reward_info else ""
            writer.writerow(
                [sim.task_id, expectations[sim.task_id].category.value, sim.trial, outcome.status, native,
                 sim.termination_reason.value, *[by_grader.get(name, "") for name in grader_names], outcome.detail]
            )

    # ---- summary.csv: per category and overall -------------------------------------------
    groups: dict[str, list[tuple[object, graders.RunOutcome]]] = defaultdict(list)
    for sim, outcome in graded:
        groups["ALL"].append((sim, outcome))
        groups[expectations[sim.task_id].category.value].append((sim, outcome))

    summary_path = out_dir / "summary.csv"
    with summary_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["group", "tasks", "runs", "errors", "unscored", "scored", "pass_rate",
                         *[f"pass^{k}" for k in range(1, trials + 1)]])
        for name in ["ALL", *sorted(g for g in groups if g != "ALL")]:
            rows = groups[name]
            scored = [(s, o) for s, o in rows if o.passed is not None]
            per_task: dict[str, list[bool]] = defaultdict(list)
            for sim, outcome in scored:
                per_task[sim.task_id].append(outcome.passed)
            writer.writerow(
                [name, len({s.task_id for s, _ in rows}), len(rows),
                 sum(o.status == "error" for _, o in rows), sum(o.status == "unscored" for _, o in rows),
                 len(scored), _rate([o.passed for _, o in scored]),
                 *[_pass_hat(dict(per_task), k) for k in range(1, trials + 1)]]
            )

    # ---- failures.md: the runs worth reading ---------------------------------------------
    failures_path = out_dir / "failures.md"
    with failures_path.open("w", encoding="utf-8") as handle:
        failed = [(s, o) for s, o in graded if o.status == "fail"]
        errors = [(s, o) for s, o in graded if o.status == "error"]
        handle.write(f"# Failures\n\n{len(failed)} failed runs, {len(errors)} errored runs (errors are not counted against the agent).\n\n")
        for sim, outcome in sorted(failed, key=lambda item: (item[0].task_id, item[0].trial)):
            handle.write(f"## {sim.task_id} trial {sim.trial} ({expectations[sim.task_id].category.value})\n\n")
            for verdict in outcome.verdicts:
                if verdict.status is graders.Status.FAIL:
                    handle.write(f"- **{verdict.rule}** `{verdict.grader}`: {verdict.detail}\n")
            handle.write("\n```\n" + transcript(sim) + "\n```\n\n")
        if errors:
            handle.write("## Errored runs\n\n")
            for sim, outcome in errors:
                handle.write(f"- {sim.task_id} trial {sim.trial}: {outcome.detail}\n")

    paths = {"grades": grades_path, "summary": summary_path, "failures": failures_path}
    if meta is not None:
        meta_path = out_dir / "meta.json"
        meta_path.write_text(json.dumps(meta, indent=2, default=str) + "\n", encoding="utf-8")
        paths["meta"] = meta_path
    return paths


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__)
        return 2
    path = Path(argv[0])
    results = Results.load(path)
    for name, written in write_reports(results, path.parent).items():
        print(f"{name}: {written}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
