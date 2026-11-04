"""Compare two runs: before and after a change, or the pipeline against the baseline.

    python -m jnana_bench.compare results/before results/after [-k 2] [--split dev]

Writes comparison.md next to the second run. The test is PAIRED: each task is compared with itself,
so the large differences in task difficulty cancel. It reports the change in pass^k with a bootstrap
interval over tasks, and names the tasks that improved and regressed.

Only compare runs that differ in one thing. If the model, the user simulator, the seed or the tau2
commit also changed, the difference is not attributable to the change you meant to measure; the
header lists every setting that differs so you can check.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from tau2.data_model.simulation import Results

from jnana_bench import metrics, report

META_KEYS = ["agent", "split", "trials", "llm_agent", "llm_user", "judge", "product_model", "embedding_backend", "retrieval_method", "repo_commit", "seed"]


def load(run_dir: Path):
    results = Results.load(run_dir / "results.json")
    meta_path = run_dir / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    expectations = report.load_expectations()
    return report.grade_all(results, expectations), expectations, meta, results.info.num_trials


def compare(a_dir: Path, b_dir: Path, k: int | None = None, group: str = "ALL") -> str:
    ga, expectations, meta_a, trials_a = load(a_dir)
    gb, _, meta_b, trials_b = load(b_dir)
    k = k or min(trials_a, trials_b)
    oa, ob = report.outcomes_of(ga, expectations, group), report.outcomes_of(gb, expectations, group)

    lines = [f"# {a_dir.name} versus {b_dir.name}", "", f"Group: {group}. k = {k}. Paired over tasks both runs scored at least {k} times.", ""]
    differing = [key for key in META_KEYS if meta_a.get(key) != meta_b.get(key)]
    lines += ["## What differs between the runs", "", "| setting | before | after |", "|---|---|---|"]
    lines += [f"| {key} | {meta_a.get(key)} | {meta_b.get(key)} |" for key in differing] or ["| (nothing recorded differs) | | |"]
    if len([key for key in differing if key not in {"repo_commit", "split"}]) > 0:
        lines += ["", "> More than the code changed. The difference below cannot be attributed to the code alone."]
    lines.append("")

    diff = metrics.paired_difference(oa, ob, k)
    verdict = "the interval excludes zero" if diff.significant else "the interval includes zero, so this run cannot tell the two apart"
    lines += ["## Headline", "",
              f"pass^{k} moved by **{diff.delta:+.3f}** (95% interval {diff.low:+.3f} to {diff.high:+.3f}) over {diff.tasks} tasks: {verdict}.",
              f"{len(diff.improved)} tasks improved, {len(diff.regressed)} regressed.", ""]

    lines += ["## By category", "", f"| category | before pass^{k} | after pass^{k} | change |", "|---|---|---|---|"]
    for name in sorted({e.category.value for e in expectations.values()}):
        xa, xb = report.outcomes_of(ga, expectations, name), report.outcomes_of(gb, expectations, name)
        try:
            va, vb = metrics.pass_hat_k(xa, k), metrics.pass_hat_k(xb, k)
        except ValueError:
            continue
        lines.append(f"| {name} | {va:.2f} | {vb:.2f} | {vb - va:+.2f} |")
    lines.append("")

    if diff.improved:
        lines += ["## Improved", "", ", ".join(diff.improved), ""]
    if diff.regressed:
        lines += ["## Regressed (read these first)", "", ", ".join(diff.regressed), ""]
    heldout = [t for t in diff.improved + diff.regressed if expectations[t].held_out]
    if heldout:
        lines += ["> Held-out tasks appear above. If you diagnosed or fixed anything by reading their failures, they are no longer held out.", ""]
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    args, k, group = [], None, "ALL"
    it = iter(argv)
    for token in it:
        if token == "-k":
            k = int(next(it))
        elif token == "--split":
            group = next(it)
        else:
            args.append(token)
    if len(args) != 2:
        print(__doc__)
        return 2
    a_dir, b_dir = Path(args[0]), Path(args[1])
    text = compare(a_dir, b_dir, k, group)
    (b_dir / "comparison.md").write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
