"""
Eval runner — score retrieval against the golden set, append a row to results.csv.

    python eval/run.py                      # dense baseline (default)
    python eval/run.py --method hybrid      # after you implement src/retrieval.py
    python eval/run.py --k 10 --label "top_k=10 experiment"

Retrieval eval needs NO LLM — only your retriever (embed query -> Chroma). On your
laptop bge embeds the query; to test the harness LOGIC offline in a firewalled box,
set LOCAL_EMBED_BACKEND=hashing (numbers won't be meaningful, but the loop runs).

This file is plumbing — you shouldn't need to edit it. It fails loudly until the
TODO metrics in eval/metrics.py are implemented.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
ROOT = EVAL_DIR.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(EVAL_DIR))

import embeddings as rag  # noqa: E402  (your pipeline: retrieve, get_chroma_collection, config)
from metrics import dedupe_to_verses, recall_at_k, reciprocal_rank  # noqa: E402  (your by-hand code)

GOLDEN_PATH = EVAL_DIR / "golden.jsonl"
RESULTS_PATH = EVAL_DIR / "results.csv"


def load_golden(path: Path) -> list[dict]:
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def get_retriever(method: str):
    """Return a callable (collection, query, k) -> ranked hits."""
    if method == "dense":
        return rag.retrieve
    if method == "hybrid":
        from retrieval import retrieve_hybrid  # your Week-3 by-hand code

        return retrieve_hybrid
    raise SystemExit(f"unknown --method: {method!r} (use 'dense' or 'hybrid')")


def mean(xs: list[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--method", default="dense", choices=["dense", "hybrid"])
    parser.add_argument("--k", type=int, default=rag.RETRIEVAL_TOP_K)
    parser.add_argument("--label", default="", help="free-text note for this run")
    args = parser.parse_args()

    golden = load_golden(GOLDEN_PATH)
    retrieve = get_retriever(args.method)
    collection = rag.get_chroma_collection()

    recalls: list[float] = []
    rrs: list[float] = []
    by_cat: dict[str, dict[str, list[float]]] = defaultdict(lambda: {"recall": [], "rr": []})

    for row in golden:
        hits = retrieve(collection, row["question"], args.k)
        ranked = dedupe_to_verses(hits)
        expected = row["expected_verse_ids"]
        r = recall_at_k(ranked, expected, args.k)
        rr = reciprocal_rank(ranked, expected)
        recalls.append(r)
        rrs.append(rr)
        cat = row.get("category", "uncategorized")
        by_cat[cat]["recall"].append(r)
        by_cat[cat]["rr"].append(rr)

    overall_recall, overall_mrr = mean(recalls), mean(rrs)

    print(f"\n=== {args.method} | k={args.k} | {len(golden)} questions | {rag.EMBEDDING_MODEL} ===")
    print(f"recall@{args.k}: {overall_recall:.3f}    MRR: {overall_mrr:.3f}")
    print("by category:")
    for cat, d in sorted(by_cat.items()):
        print(f"  {cat:18} recall@{args.k}={mean(d['recall']):.3f}  MRR={mean(d['rr']):.3f}  (n={len(d['recall'])})")

    header = ["date", "method", "embed_model", "k", "n", "recall_at_k", "mrr", "label"]
    record = [
        datetime.now().isoformat(timespec="seconds"),
        args.method,
        rag.EMBEDDING_MODEL,
        args.k,
        len(golden),
        round(overall_recall, 4),
        round(overall_mrr, 4),
        args.label,
    ]
    is_new = not RESULTS_PATH.exists()
    with open(RESULTS_PATH, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if is_new:
            writer.writerow(header)
        writer.writerow(record)
    print(f"\nappended row to {RESULTS_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
