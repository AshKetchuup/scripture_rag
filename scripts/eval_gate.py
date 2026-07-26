"""Fail the build if retrieval quality regressed.

    python eval/run.py --method hybrid --k 5 --label ci
    python scripts/eval_gate.py --min-recall 0.39 --min-mrr 0.38

Reads the row eval/run.py just appended to eval/results.csv and compares it against
floors. Deliberately a SEPARATE script: eval/run.py measures, this decides, so the
threshold is a deployment policy rather than something baked into the harness.

Floors sit a little under the current numbers (recall@5 0.442, MRR 0.440 on golden
set v2) so normal run-to-run drift does not block a deploy, but a real regression
does. Raise them as retrieval improves — a gate that never moves stops being a gate.
Floors are only comparable within one version of eval/golden.jsonl: re-annotating the
gold moves the numbers without touching the retriever, so re-baseline them together.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

RESULTS_PATH = Path(__file__).resolve().parent.parent / "eval" / "results.csv"


def latest_row(path: Path) -> dict:
    with open(path, encoding="utf-8") as handle:
        rows = [row for row in csv.DictReader(handle) if row.get("recall_at_k")]
    if not rows:
        raise SystemExit(f"no scored runs in {path} — did eval/run.py run first?")
    return rows[-1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-recall", type=float, default=0.39)
    parser.add_argument("--min-mrr", type=float, default=0.38)
    parser.add_argument("--results", type=Path, default=RESULTS_PATH)
    args = parser.parse_args()

    row = latest_row(args.results)
    recall, mrr = float(row["recall_at_k"]), float(row["mrr"])

    print(f"latest run : {row.get('method')} k={row.get('k')} n={row.get('n')} ({row.get('embed_model')})")
    print(f"recall@k   : {recall:.3f}  (floor {args.min_recall:.3f})")
    print(f"MRR        : {mrr:.3f}  (floor {args.min_mrr:.3f})")

    failures = []
    if recall < args.min_recall:
        failures.append(f"recall@k {recall:.3f} < {args.min_recall:.3f}")
    if mrr < args.min_mrr:
        failures.append(f"MRR {mrr:.3f} < {args.min_mrr:.3f}")

    if failures:
        print("\nEVAL GATE FAILED: " + "; ".join(failures), file=sys.stderr)
        print("Retrieval regressed. Fix it, or move the floor deliberately.", file=sys.stderr)
        return 1

    print("\neval gate passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
