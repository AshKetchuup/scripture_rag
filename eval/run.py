"""
Eval runner — score retrieval against the golden set, append a row to results.csv.

    python eval/run.py                      # dense baseline (default)
    python eval/run.py --method hybrid      # after you implement src/retrieval.py
    python eval/run.py --method graph       # dense seed + 1-hop graph expansion
    python eval/run.py --k 10 --label "top_k=10 experiment"

TWO KNOBS, DELIBERATELY SEPARATE (this matters — see eval/README.md):
    --n-chunks  how many CHUNKS the retriever fetches (5 commentators per verse, so
                fetching 5 chunks may collapse to 1 unique verse)
    --k         the VERSE-level cutoff the metrics are computed at
Metrics are verse-level, so n_chunks must be >> k or recall@k is capped by your
chunking rather than measuring your retriever.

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
import windows  # noqa: E402  (DENSE_UNIT: chunk | window)
from metrics import (  # noqa: E402  (your by-hand code)
    dedupe_to_verses,
    filter_outcome,
    first_hit_rank,
    leg_attribution,
    recall_at_k,
    reciprocal_rank,
)

GOLDEN_PATH = EVAL_DIR / "golden.jsonl"
RESULTS_PATH = EVAL_DIR / "results.csv"
BY_CATEGORY_PATH = EVAL_DIR / "by_category.csv"
RUNS_DIR = EVAL_DIR / "runs"  # per-question detail dumps, for failure analysis

# results.csv is one row per RUN. Per-category scores go to by_category.csv in LONG
# format (one row per run x category) joined on run_id, rather than as 2 columns per
# category here — there are already 9 categories, and adding a 10th would otherwise
# invalidate the header of every historical row.
RESULTS_HEADER = [
    "run_id",
    "date",
    "method",
    "embed_model",
    "k",
    "n_chunks",
    "n",
    "recall_at_k",
    "mrr",
    "pct_correct_dense_only",
    "pct_correct_bm25_only",
    "pct_correct_both_legs",
    "pct_queries_filtered",
    "pct_filters_excluded_gold",
    "mean_first_hit_rank",
    "mean_unique_verses",
    "dense_unit",
    "rerank",
    "label",
]
BY_CATEGORY_HEADER = ["run_id", "method", "k", "category", "n", "recall_at_k", "mrr"]


def load_golden(path: Path) -> list[dict]:
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def get_retriever(method: str):
    """Return a callable (collection, query, n_chunks) -> ranked hits."""
    if method == "dense":
        return rag.retrieve
    if method == "hybrid":
        from retrieval import retrieve_hybrid  # your Week-3 by-hand code

        return retrieve_hybrid
    if method == "graph":
        from graph_retrieval import retrieve_graph

        return retrieve_graph
    raise SystemExit(f"unknown --method: {method!r} (use 'dense', 'hybrid' or 'graph')")


def mean(xs: list[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


UNIMPLEMENTED: set[str] = set()


def attempt(fn, *args):
    """Call a metric, or return None if it's still a NotImplementedError stub.

    The Week-2 metrics are load-bearing and still fail loudly. The Week-3 hybrid
    diagnostics are additive, so a missing one leaves its cell blank instead of
    blocking the whole run — implement them one at a time and re-run.
    """
    try:
        return fn(*args)
    except NotImplementedError:
        UNIMPLEMENTED.add(fn.__name__)
        return None


def percent(count: int, total: int) -> float | str:
    return round(100.0 * count / total, 1) if total else ""


def blank_if_none(value):
    return "" if value is None else value


def append_row(path: Path, header: list[str], rows: list[list]) -> None:
    """Append to a CSV, widening an older narrower header in place if needed.

    results.csv predates the hybrid-stat columns. Appending wider rows under the
    old header would silently produce a ragged file that pandas refuses to read,
    so if the existing header is a prefix of the current one, rewrite the file with
    the new header and pad the historical rows with blanks. Their recall/MRR values
    are preserved exactly — old runs genuinely have no leg attribution to report.
    """
    if path.exists():
        with open(path, newline="", encoding="utf-8") as f:
            existing = list(csv.reader(f))
        if existing and existing[0] != header:
            old_header = existing[0]
            index_of = {name: i for i, name in enumerate(old_header)}
            migrated = [
                [row[index_of[name]] if name in index_of and index_of[name] < len(row) else "" for name in header]
                for row in existing[1:]
            ]
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(header)
                writer.writerows(migrated)
            print(f"[migrated {path.name} to the new {len(header)}-column header — {len(migrated)} old rows padded]")

    is_new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if is_new:
            writer.writerow(header)
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--method", default="dense", choices=["dense", "hybrid", "graph"])
    parser.add_argument("--k", type=int, default=rag.RETRIEVAL_TOP_K, help="VERSE-level cutoff for the metrics")
    parser.add_argument(
        "--n-chunks", type=int, default=None, help="chunks the retriever fetches (default: 10x k, min 50)"
    )
    parser.add_argument("--label", default="", help="free-text note for this run")
    parser.add_argument(
        "--dense-unit", choices=["chunk", "window"], default=None,
        help="what bge embeds: whole chunks (truncated at 512 tokens) or windows (src/windows.py)",
    )
    parser.add_argument("--rerank", action="store_true", help="cross-encoder rerank the fused pool (hybrid only)")
    args = parser.parse_args()
    if args.rerank:
        import retrieval

        retrieval.RERANK_ENABLED = True
    if args.dense_unit:
        windows.DENSE_UNIT = args.dense_unit
    n_chunks = args.n_chunks if args.n_chunks is not None else max(50, args.k * 10)

    golden = load_golden(GOLDEN_PATH)
    retrieve = get_retriever(args.method)
    collection = rag.get_chroma_collection()

    # The filters the hybrid retriever will apply, recomputed here so the eval can
    # judge them. Only hybrid parses filters; dense/graph report "none".
    if args.method == "hybrid":
        from retrieval import resolve_filters
    else:
        def resolve_filters(question, context=""):
            return {}

    recalls: list[float] = []
    rrs: list[float] = []
    by_cat: dict[str, dict[str, list[float]]] = defaultdict(lambda: {"recall": [], "rr": []})
    per_question: list[dict] = []
    leg_totals: dict[str, int] = defaultdict(int)
    filter_counts: dict[str, int] = defaultdict(int)
    first_hit_ranks: list[int] = []

    for row in golden:
        hits = retrieve(collection, row["question"], n_chunks)
        ranked = dedupe_to_verses(hits)
        expected = row["expected_verse_ids"]
        r = recall_at_k(ranked, expected, args.k)
        rr = reciprocal_rank(ranked, expected)
        recalls.append(r)
        rrs.append(rr)
        cat = row.get("category", "uncategorized")
        by_cat[cat]["recall"].append(r)
        by_cat[cat]["rr"].append(rr)

        filters = resolve_filters(row["question"])
        legs = attempt(leg_attribution, hits, expected, args.k) or {}
        for leg, count in legs.items():
            leg_totals[leg] += count
        outcome = attempt(filter_outcome, filters, expected)
        if outcome is not None:
            filter_counts[outcome] += 1
        rank = attempt(first_hit_rank, ranked, expected)
        if rank is not None:
            first_hit_ranks.append(rank)

        per_question.append(
            {
                "id": row.get("id"),
                "category": cat,
                "question": row["question"],
                "expected": " ".join(expected),
                "retrieved_top_k": " ".join(ranked[: args.k]),
                "missed": " ".join(v for v in expected if v not in ranked[: args.k]),
                "recall_at_k": round(r, 4),
                "rr": round(rr, 4),
                "unique_verses": len(ranked),
                "first_hit_rank": blank_if_none(rank),
                "found_by": " ".join(f"{leg}:{count}" for leg, count in sorted(legs.items())),
                "filters": " ".join(
                    f"{field}={'|'.join(value) if isinstance(value, list) else value}"
                    for field, value in sorted(filters.items())
                ),
                "filter_outcome": blank_if_none(outcome),
            }
        )

    overall_recall, overall_mrr = mean(recalls), mean(rrs)
    correct_total = sum(leg_totals.values())
    filtered_queries = sum(count for outcome, count in filter_counts.items() if outcome != "none")
    excluded_queries = filter_counts.get("excluded", 0)

    print(f"\n=== {args.method} | k={args.k} verses | n_chunks={n_chunks} | {len(golden)} Qs | {rag.EMBEDDING_MODEL} | dense_unit={windows.DENSE_UNIT} ===")
    print(f"recall@{args.k}: {overall_recall:.3f}    MRR: {overall_mrr:.3f}")
    print(f"unique verses per query (mean): {mean([float(q['unique_verses']) for q in per_question]):.1f}")
    if correct_total:
        legs = "  ".join(f"{leg}={leg_totals[leg]} ({percent(leg_totals[leg], correct_total)}%)" for leg in sorted(leg_totals))
        print(f"correct verses by leg: {legs}   [bm25-only = what dense alone would have missed]")
    if filter_counts:
        print(
            f"filters fired on {filtered_queries}/{len(golden)} queries; "
            f"{excluded_queries} excluded a gold verse"
            + ("  <-- these are unwinnable, fix the filter" if excluded_queries else "")
        )
    if first_hit_ranks:
        print(f"mean rank of first correct verse: {mean(first_hit_ranks):.2f}  (over {len(first_hit_ranks)} found)")
    print("by category:")
    for cat, d in sorted(by_cat.items()):
        print(f"  {cat:20} recall@{args.k}={mean(d['recall']):.3f}  MRR={mean(d['rr']):.3f}  (n={len(d['recall'])})")

    if UNIMPLEMENTED:
        print(f"\n[hybrid stats skipped — still stubs in eval/metrics.py: {', '.join(sorted(UNIMPLEMENTED))}]")
        print("[their columns are blank in results.csv until you implement them]")

    RUNS_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    detail_path = RUNS_DIR / f"{stamp}_{args.method}_k{args.k}_n{n_chunks}.csv"
    with open(detail_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(per_question[0]))
        writer.writeheader()
        writer.writerows(per_question)
    print(f"\nper-question detail -> {detail_path.relative_to(ROOT)}   (sort by recall_at_k for failure analysis)")

    run_id = f"{stamp}_{args.method}_k{args.k}"
    record = [
        run_id,
        datetime.now().isoformat(timespec="seconds"),
        args.method,
        rag.EMBEDDING_MODEL,
        args.k,
        n_chunks,
        len(golden),
        round(overall_recall, 4),
        round(overall_mrr, 4),
        percent(leg_totals.get("dense", 0), correct_total),
        percent(leg_totals.get("bm25", 0), correct_total),
        percent(leg_totals.get("both", 0), correct_total),
        percent(filtered_queries, len(golden)) if filter_counts else "",
        percent(excluded_queries, len(golden)) if filter_counts else "",
        round(mean(first_hit_ranks), 2) if first_hit_ranks else "",
        round(mean([float(q["unique_verses"]) for q in per_question]), 1),
        windows.DENSE_UNIT,
        int(args.rerank),
        args.label,
    ]
    append_row(RESULTS_PATH, RESULTS_HEADER, [record])
    print(f"\nappended row to {RESULTS_PATH.relative_to(ROOT)}  (run_id {run_id})")

    append_row(
        BY_CATEGORY_PATH,
        BY_CATEGORY_HEADER,
        [
            [run_id, args.method, args.k, cat, len(d["recall"]), round(mean(d["recall"]), 4), round(mean(d["rr"]), 4)]
            for cat, d in sorted(by_cat.items())
        ],
    )
    print(f"per-category breakdown -> {BY_CATEGORY_PATH.relative_to(ROOT)}  (join to results.csv on run_id)")


if __name__ == "__main__":
    main()
