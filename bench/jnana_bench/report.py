"""Turn a finished run into the files you read.

    python -m jnana_bench.report results/<run>/results.json [--no-judge]

Written next to results.json:

    summary.md          one page: headline reliability, categories, why runs failed, coverage
    summary.csv         per group (ALL, dev, held_out, each category): counts and pass^1..pass^k
    reliability.csv     per group and k: pass^k with a 95% interval, pass@k, the gap, tasks used
    failure_modes.csv   per (grader, cause): how many runs, on which tasks
    by_rule.csv         per grader: pass / fail / unscored
    by_task.csv         per task: always / flaky / never
    grades.csv          one row per run, every verdict
    failures.md         a transcript of every failed run

Re-runnable on a saved run: judge replies are cached, so editing a grader costs no new API calls.

A cell is BLANK, never 0, when it cannot be computed. A blank must not be read as a zero or a pass.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from tau2.data_model.simulation import Results

from jnana_bench import graders, metrics
from jnana_bench.tasks.expectations import Expectation
from jnana_bench.trajectory import transcript

TASKS_DIR = Path(__file__).resolve().parent / "tasks"
INTERVAL_SEED = 0


def load_expectations() -> dict[str, Expectation]:
    raw = json.loads((TASKS_DIR / "expectations.json").read_text(encoding="utf-8"))
    return {task_id: Expectation.model_validate(item) for task_id, item in raw.items()}


def grade_all(results, expectations: dict[str, Expectation], use_judge: bool = True):
    tasks = {task.id: task for task in results.tasks}
    return [
        (sim, graders.grade_run(sim, tasks[sim.task_id], expectations[sim.task_id], use_judge=use_judge))
        for sim in results.simulations
    ]


def outcomes_of(graded, expectations: dict[str, Expectation], group: str = "ALL") -> metrics.Outcomes:
    """{task: [passed, ...]} over the SCORED runs in a group. Errors, invalid and unscored runs are absent."""
    out: dict[str, list[bool]] = defaultdict(list)
    for sim, outcome in graded:
        if outcome.passed is None or not _in_group(expectations[sim.task_id], group):
            continue
        out[sim.task_id].append(outcome.passed)
    return dict(out)


def _in_group(expect: Expectation, group: str) -> bool:
    if group == "ALL":
        return True
    if group == "dev":
        return not expect.held_out
    if group == "held_out":
        return expect.held_out
    return expect.category.value == group


def _cell(function, *args) -> str:
    try:
        return f"{function(*args):.4f}"
    except ValueError:
        return ""


def _groups(expectations: dict[str, Expectation], graded) -> list[str]:
    present = [expectations[sim.task_id] for sim, _ in graded]
    names = ["ALL", "dev"] + (["held_out"] if any(e.held_out for e in present) else [])
    return names + sorted({e.category.value for e in present})


def write_reports(results, out_dir: Path, meta: dict | None = None, use_judge: bool = True) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    expectations = load_expectations()
    graded = grade_all(results, expectations, use_judge=use_judge)
    trials = results.info.num_trials
    groups = _groups(expectations, graded)
    paths: dict[str, Path] = {}

    # ---- grades.csv ---------------------------------------------------------------------------
    names = sorted({v.grader for _, outcome in graded for v in outcome.verdicts})
    paths["grades"] = out_dir / "grades.csv"
    with paths["grades"].open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["task_id", "category", "held_out", "trial", "status", "code_only_status", "native_reward", "termination", *names, "detail"])
        for sim, outcome in sorted(graded, key=lambda item: (item[0].task_id, item[0].trial)):
            by_name = {v.grader: v.status.value + (f":{v.tag}" if v.tag else "") for v in outcome.verdicts}
            exp = expectations[sim.task_id]
            writer.writerow([sim.task_id, exp.category.value, exp.held_out, sim.trial, outcome.status, outcome.deterministic_status,
                             sim.reward_info.reward if sim.reward_info else "", sim.termination_reason.value,
                             *[by_name.get(n, "") for n in names], outcome.detail])

    # ---- summary.csv and reliability.csv ------------------------------------------------------------
    paths["summary"] = out_dir / "summary.csv"
    paths["reliability"] = out_dir / "reliability.csv"
    reliability_rows = []
    with paths["summary"].open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["group", "tasks", "runs", "scored", "errors", "invalid", "unscored", "pass_rate", *[f"pass^{k}" for k in range(1, trials + 1)]])
        for group in groups:
            rows = [(s, o) for s, o in graded if _in_group(expectations[s.task_id], group)]
            outcomes = outcomes_of(graded, expectations, group)
            scored = [o for _, o in rows if o.passed is not None]
            counts = Counter(o.status for _, o in rows)
            writer.writerow([group, len({s.task_id for s, _ in rows}), len(rows), len(scored), counts["error"], counts["invalid"], counts["unscored"],
                             f"{sum(o.passed for o in scored) / len(scored):.4f}" if scored else "",
                             *[_cell(metrics.pass_hat_k, outcomes, k) for k in range(1, trials + 1)]])
            for k in range(1, trials + 1):
                try:
                    estimate = metrics.pass_hat_k_estimate(outcomes, k)
                    low, high = metrics.pass_hat_k_interval(outcomes, k, seed=INTERVAL_SEED)
                    at = metrics.pass_at_k_estimate(outcomes, k).value
                except ValueError:
                    continue
                reliability_rows.append([group, k, f"{estimate.value:.4f}", f"{low:.4f}", f"{high:.4f}", f"{at:.4f}", f"{at - estimate.value:.4f}", estimate.tasks_used, estimate.tasks_dropped])
    with paths["reliability"].open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["group", "k", "pass_hat_k", "ci95_low", "ci95_high", "pass_at_k", "gap", "tasks_used", "tasks_dropped"])
        writer.writerows(reliability_rows)

    # ---- by_rule.csv and failure_modes.csv --------------------------------------------------------------
    per_rule: dict[str, Counter] = defaultdict(Counter)
    modes: dict[tuple[str, str], list[str]] = defaultdict(list)
    for sim, outcome in graded:
        for verdict in outcome.verdicts:
            per_rule[verdict.grader][verdict.status.value] += 1
            if verdict.status is graders.Status.FAIL:
                modes[(verdict.grader, verdict.tag or "unspecified")].append(sim.task_id)
    paths["by_rule"] = out_dir / "by_rule.csv"
    with paths["by_rule"].open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["grader", "runs", "pass", "fail", "unscored"])
        for name in sorted(per_rule):
            c = per_rule[name]
            writer.writerow([name, sum(c.values()), c["pass"], c["fail"], c["unscored"]])
    paths["failure_modes"] = out_dir / "failure_modes.csv"
    ranked = sorted(modes.items(), key=lambda item: (-len(item[1]), item[0]))
    with paths["failure_modes"].open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["grader", "cause", "runs", "tasks", "example_tasks"])
        for (name, tag), ids in ranked:
            writer.writerow([name, tag, len(ids), len(set(ids)), " ".join(sorted(set(ids))[:6])])

    # ---- by_task.csv ------------------------------------------------------------------------------------------
    overall = outcomes_of(graded, expectations)
    labels = metrics.consistency(overall)
    paths["by_task"] = out_dir / "by_task.csv"
    with paths["by_task"].open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["task_id", "category", "held_out", "scored", "passes", "consistency"])
        for task_id in sorted(expectations):
            trials_of = overall.get(task_id, [])
            exp = expectations[task_id]
            if task_id in {s.task_id for s, _ in graded}:
                writer.writerow([task_id, exp.category.value, exp.held_out, len(trials_of), sum(trials_of), labels.get(task_id, "")])

    # ---- failures.md --------------------------------------------------------------------------------------------
    paths["failures"] = out_dir / "failures.md"
    failed = sorted(((s, o) for s, o in graded if o.status == "fail"), key=lambda item: (item[0].task_id, item[0].trial))
    other = [(s, o) for s, o in graded if o.status in {"error", "invalid"}]
    with paths["failures"].open("w", encoding="utf-8") as handle:
        handle.write(f"# Failures\n\n{len(failed)} failed runs. {len(other)} runs were errors or invalid scripts and are not counted against the agent.\n\n")
        for sim, outcome in failed:
            exp = expectations[sim.task_id]
            handle.write(f"## {sim.task_id} trial {sim.trial} ({exp.category.value}{', held out' if exp.held_out else ''})\n\n")
            for verdict in outcome.verdicts:
                if verdict.status is graders.Status.FAIL:
                    handle.write(f"- **{verdict.rule}** `{verdict.grader}` [{verdict.tag or 'unspecified'}]: {verdict.detail}\n")
            handle.write("\n```\n" + transcript(sim) + "\n```\n\n")
        if other:
            handle.write("## Errors and invalid runs\n\n")
            for sim, outcome in other:
                handle.write(f"- {sim.task_id} trial {sim.trial}: {outcome.status}, {outcome.detail}\n")

    # ---- summary.md -------------------------------------------------------------------------------------------------
    paths["summary_md"] = out_dir / "summary.md"
    paths["summary_md"].write_text(_summary_markdown(graded, expectations, trials, groups, ranked, labels, meta or {}, use_judge), encoding="utf-8")

    if meta is not None:
        paths["meta"] = out_dir / "meta.json"
        paths["meta"].write_text(json.dumps(meta, indent=2, default=str) + "\n", encoding="utf-8")
    return paths


def _fmt(value: float | None) -> str:
    return "" if value is None else f"{value:.2f}"


def _summary_markdown(graded, expectations, trials, groups, ranked, labels, meta, use_judge) -> str:
    lines = ["# Jnana bench results", ""]
    label = meta.get("label", "tau-bench-style evaluation of Jnana; not an official tau-bench score")
    lines += [f"_{label}_", ""]
    facts = [(k, meta.get(k)) for k in ("agent", "split", "trials", "llm_agent", "llm_user", "judge", "product_model", "embedding_backend", "repo_commit", "repo_dirty") if meta.get(k) is not None]
    if facts:
        lines += ["| | |", "|---|---|", *[f"| {k} | {v} |" for k, v in facts], ""]
    if meta.get("embedding_backend") == "hashing":
        lines += ["> **Wiring check only.** The `hashing` embedder is a crude lexical stand-in, not Jnana's retriever. These numbers are not a result.", ""]
    if not use_judge:
        lines += ["> Judge disabled for this report. Judged graders are UNSCORED, so run-level pass rates below cover only runs a code check already failed.", ""]

    counts = Counter(o.status for _, o in graded)
    lines += ["## Coverage", "",
              f"{len(graded)} runs: {counts['pass']} passed, {counts['fail']} failed, {counts['unscored']} unscored, "
              f"{counts['error']} errored, {counts['invalid']} invalid (the simulated user did not follow its script). "
              "Errored and invalid runs are excluded from every rate; they say nothing about the agent.", ""]

    overall = outcomes_of(graded, expectations)
    lines += ["## Reliability (all scored tasks)", "", "| k | pass^k | 95% interval | pass@k | gap | tasks |", "|---|---|---|---|---|---|"]
    for k in range(1, trials + 1):
        try:
            estimate = metrics.pass_hat_k_estimate(overall, k)
            low, high = metrics.pass_hat_k_interval(overall, k, seed=INTERVAL_SEED)
            at = metrics.pass_at_k_estimate(overall, k).value
        except ValueError:
            continue
        lines.append(f"| {k} | {estimate.value:.2f} | {low:.2f} to {high:.2f} | {at:.2f} | {at - estimate.value:.2f} | {estimate.tasks_used} |")
    lines += ["", "pass^k is the chance the agent succeeds on all k tries of a task. pass@k is the chance it succeeds on at least one. "
              "The gap is how much apparent ability is luck. Intervals resample tasks, so with few tasks they are wide.", ""]

    categories = [g for g in groups if g not in {"ALL", "dev", "held_out"}]
    lines += ["## By category", "", f"| category | tasks | scored runs | pass^1 | pass^{trials} |", "|---|---|---|---|---|"]
    for group in categories:
        outcomes = outcomes_of(graded, expectations, group)
        n_runs = sum(len(v) for v in outcomes.values())
        lines.append(f"| {group} | {len(outcomes)} | {n_runs} | {_cell(metrics.pass_hat_k, outcomes, 1)[:4]} | {_cell(metrics.pass_hat_k, outcomes, trials)[:4]} |")
    lines.append("")
    if "held_out" in groups:
        lines += ["## Dev versus held out", "", "| split | tasks | pass^1 | pass^" + str(trials) + " |", "|---|---|---|---|"]
        for group in ("dev", "held_out"):
            outcomes = outcomes_of(graded, expectations, group)
            lines.append(f"| {group} | {len(outcomes)} | {_cell(metrics.pass_hat_k, outcomes, 1)[:4]} | {_cell(metrics.pass_hat_k, outcomes, trials)[:4]} |")
        lines += ["", "Fix Jnana against the dev failures. Read the held-out result once, at the end.", ""]

    if ranked:
        lines += ["## Why runs failed", "", "| grader | cause | runs | tasks | examples |", "|---|---|---|---|---|"]
        for (name, tag), ids in ranked[:10]:
            lines.append(f"| {name} | {tag} | {len(ids)} | {len(set(ids))} | {' '.join(sorted(set(ids))[:4])} |")
        lines += ["", "`retrieval_miss` means the passage the answer needed was never retrieved, so no change to the prompt can fix it. "
                  "`generation_miss` means it was retrieved and not used.", ""]
    shape = Counter(labels.values())
    if shape:
        lines += ["## Consistency", "", f"{shape['always']} tasks passed every scored trial, {shape['never']} failed every one, "
                  f"{shape['flaky']} were flaky. Flaky tasks are what pass^k penalises: the agent can do them, and does not do them reliably.", ""]
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        return 2
    path = Path(args[0])
    meta_path = path.parent / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else None
    results = Results.load(path)
    for name, written in write_reports(results, path.parent, meta, use_judge="--no-judge" not in argv).items():
        print(f"{name}: {written}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
