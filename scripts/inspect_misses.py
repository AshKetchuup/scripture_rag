"""Side-by-side retrieval diagnosis: for every golden question, what was expected vs what came back.

    python scripts/inspect_misses.py                 # hybrid, no rerank -> eval/diagnosis.md
    python scripts/inspect_misses.py --rerank        # look at the reranked order instead
    python scripts/inspect_misses.py --only miss     # miss | buried | partial | ok | all (default: not ok)

Each question is bucketed by where its gold verses sit in the unique-verse ranking:
    miss     no gold verse in the top POOL chunks      -> pool problem (nothing downstream can fix it)
    buried   first gold verse is ranked below k         -> ordering problem (reranker territory)
    partial  first gold verse in the top k, not all     -> usually label breadth / neighbours
    ok       every gold verse in the top k

and gets numbers to help classify WHY it failed (you make the call, the numbers only point):
    word_overlap  share of the question's content words that appear anywhere in the gold chunks.
                  Low (< ~0.3) = the question and the gold share no vocabulary -> vocab gap or paraphrase gap.
    gold_dist     best dense cosine distance from the query to any gold chunk
    top_dist      best dense cosine distance to anything that was retrieved in the top k
                  gold_dist close to top_dist (gap < ~0.05) = near-miss -> label problem / reranker
                  gold_dist far above top_dist            -> dense retrieval does not see the gold at all
    adjacent      a retrieved top-k verse is within 3 verses of a gold verse in the same chapter
                  -> likely a LABEL problem (same passage, not in expected_verse_ids)

Read the markdown and write one of these next to each question:
    1 vocab gap (concept lexicon / BM25 expansion)   2 paraphrase gap (query rewrite / HyDE)
    3 label problem (fix golden set)                 4 filter/tokenizer bug   5 ordering (reranker)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "eval"))

import embeddings as rag  # noqa: E402
import retrieval  # noqa: E402
from metrics import dedupe_to_verses  # noqa: E402

STOP = set(
    "what does how should about with that this have from your their there which where when "
    "would could into over than then them they been being were will also some such only "
    "gita bhagavad teach teaches say says tell explain mean means".split()
)
VERSE_RE = re.compile(r"BG(\d+)\.(\d+)")


def verse_parts(verse_id: str) -> tuple[int, int] | None:
    match = VERSE_RE.fullmatch(verse_id)
    return (int(match[1]), int(match[2])) if match else None


def verse_snippet(verse_id: str, limit: int = 260) -> str:
    """Transliteration + one English text for a verse, from data/raw."""
    parts = verse_parts(verse_id)
    path = rag.RAW_DATA_DIR / f"bhagavadgita_chapter_{parts[0]}_slok_{parts[1]}.json"
    if not path.exists():
        return "(verse file not found)"
    data = json.loads(path.read_text(encoding="utf-8"))
    translit = str(data.get("transliteration", "")).replace("\n", " ")[:120]
    english = ""
    for key in rag.COMMENTATOR_KEYS:
        entry = data.get(key)
        if isinstance(entry, dict) and entry.get("et"):
            english = f"[{key}] {str(entry['et']).strip()}"
            break
    return f"{translit} || {english}"[:limit].replace("\n", " ")


def chunk_vectors(collection, chunk_ids: list[str]) -> np.ndarray:
    got = collection.get(ids=chunk_ids, include=["embeddings"])
    vectors = np.array(got["embeddings"], dtype=float) if len(got["ids"]) else np.zeros((0, 1))
    if len(vectors):
        vectors /= np.linalg.norm(vectors, axis=1, keepdims=True) + 1e-12
    return vectors


def best_distance(collection, query_vector: np.ndarray, verse_ids) -> float:
    chunk_ids = [f"{v}::{c}" for v in verse_ids for c in rag.COMMENTATOR_KEYS]
    vectors = chunk_vectors(collection, chunk_ids)
    if not len(vectors):
        return float("nan")
    return float(1.0 - (vectors @ query_vector).max())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--pool", type=int, default=30, help="chunks counted as 'the pool' for miss vs buried")
    parser.add_argument("--n-chunks", type=int, default=100)
    parser.add_argument("--rerank", action="store_true")
    parser.add_argument("--only", default="notok", choices=["notok", "miss", "buried", "partial", "ok", "all"])
    parser.add_argument("--out", default=str(ROOT / "eval" / "diagnosis.md"))
    args = parser.parse_args()

    retrieval.RERANK_ENABLED = args.rerank
    collection = rag.get_chroma_collection()
    golden = [json.loads(line) for line in open(ROOT / "eval" / "golden.jsonl", encoding="utf-8") if line.strip()]

    blocks, counts = [], {"miss": 0, "buried": 0, "partial": 0, "ok": 0}
    for row in golden:
        question, expected = row["question"], row["expected_verse_ids"]
        hits = retrieval.retrieve_hybrid(collection, question, args.n_chunks)
        ranked = dedupe_to_verses(hits)
        pool_verses = set(dedupe_to_verses(hits[: args.pool]))
        top_k = ranked[: args.k]
        found_top = [v for v in expected if v in top_k]
        found_pool = [v for v in expected if v in pool_verses]

        if not found_pool:
            bucket = "miss"
        elif not found_top:
            bucket = "buried"
        elif len(found_top) < len(expected):
            bucket = "partial"
        else:
            bucket = "ok"
        counts[bucket] += 1
        if (args.only == "notok" and bucket == "ok") or args.only not in ("notok", "all", bucket):
            continue

        words = {w for w in re.findall(r"[a-z]{4,}", question.lower()) if w not in STOP}
        gold_chunks = collection.get(
            ids=[f"{v}::{c}" for v in expected for c in rag.COMMENTATOR_KEYS], include=["documents"]
        )
        gold_text = " ".join(gold_chunks["documents"]).lower()
        overlap = (sum(w in gold_text for w in words) / len(words)) if words else float("nan")

        query_vector = np.array(rag.embed_query(question), dtype=float)
        query_vector /= np.linalg.norm(query_vector) + 1e-12
        gold_dist = best_distance(collection, query_vector, expected)
        top_dist = best_distance(collection, query_vector, top_k)

        adjacent = []
        for got in top_k:
            gp = verse_parts(got)
            for want in expected:
                wp = verse_parts(want)
                if gp and wp and got != want and gp[0] == wp[0] and abs(gp[1] - wp[1]) <= 3:
                    adjacent.append(f"{got}~{want}")

        first_rank = next((i + 1 for i, v in enumerate(ranked) if v in expected), None)
        lines = [
            f"## Q{row['id']} [{row.get('category', '?')}]  **{bucket.upper()}**  — {question}",
            f"- expected: {expected}   found in top {args.k}: {found_top or 'none'}   first gold verse rank: {first_rank}",
            f"- word_overlap={overlap:.2f}   gold_dist={gold_dist:.3f}   top_dist={top_dist:.3f}   "
            f"gap={gold_dist - top_dist:+.3f}   adjacent={adjacent or 'none'}",
            "- **gold says:**",
            *[f"  - `{v}` {verse_snippet(v)}" for v in expected],
            f"- **retrieved top {args.k}:**",
        ]
        shown = 0
        for hit in hits:
            verse = hit["meta"]["_id"]
            if shown >= args.k:
                break
            mark = "✔" if verse in expected else " "
            lines.append(
                f"  - {mark} `{verse}` {hit['meta']['commentator']:8s} ({hit.get('found_by', '?')}) "
                f"{hit['text'][len(verse):][:150].strip()!r}"
            )
            shown += 1
        lines += ["- **your verdict (1 vocab / 2 paraphrase / 3 label / 4 bug / 5 ordering):** ", ""]
        blocks.append("\n".join(lines))

    header = (
        f"# Retrieval diagnosis — hybrid{' + rerank' if args.rerank else ''}, k={args.k}, pool={args.pool} chunks\n\n"
        f"buckets over {len(golden)} questions: {counts}\n\n"
        "Legend in the script docstring. Fill in the verdict line, then count the verdicts.\n\n"
    )
    Path(args.out).write_text(header + "\n".join(blocks), encoding="utf-8")
    print(f"{counts}  ->  {args.out}  ({len(blocks)} questions written)")


if __name__ == "__main__":
    main()
