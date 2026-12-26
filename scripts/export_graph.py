"""
Write the graph the web app draws: web/src/data/graph.json.

    python scripts/export_graph.py           # after any change to the corpus or the lexicon
    python scripts/export_graph.py --check   # exit 1 if the committed file is out of date (CI)

The page reads a committed file rather than an API, so it opens at once even while a
free-tier backend is still waking up. --check is what keeps the two honest.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import networkx as nx  # noqa: E402

import build_graph as bg  # noqa: E402
import embeddings as rag  # noqa: E402
from concepts import load_lexicon  # noqa: E402

OUT_PATH = ROOT / "web" / "src" / "data" / "graph.json"
WIDTH, HEIGHT = 1100, 860
VERSES_PER_TOPIC = 12
READINGS_PER_TOPIC = 3  # verses shown with all their commentators side by side
WORDS_PER_COMMENTATOR = 5
EXCERPT_CHARS = 260


def excerpt(text: str, start: int, end: int) -> str:
    """The sentence around a mention, cut at word boundaries if it runs long."""
    left = max((m.end() for m in re.finditer(r"[.!?]['\"\u2019\u201d)]?\s+", text[:start])), default=0)
    stop = re.search(r"[.!?]['\"\u2019\u201d)]?(?=\s|$)", text[end:])
    right = end + stop.end() if stop else len(text)
    if right - left > EXCERPT_CHARS:
        half = (EXCERPT_CHARS - (end - start)) // 2
        wide_left, wide_right = max(left, start - half), min(right, end + half)
        wide_left = left if wide_left == left else text.find(" ", wide_left) + 1
        wide_right = right if wide_right == right else text.rfind(" ", end, wide_right)
        wide_right = max(wide_right, end)
        body = ("" if wide_left == left else "… ") + text[wide_left:wide_right] + ("" if wide_right == right else " …")
    else:
        body = text[left:right]
    return re.sub(r"\s+", " ", re.sub(r"^\d+\.\d+\s+", "", body)).strip()


def topic_radius(count: int) -> float:
    return round(4 + 0.95 * math.sqrt(count), 1)


def layout(topics: list[dict], edges: list[tuple[str, str, float]]) -> dict[str, tuple[float, float]]:
    """Fixed positions: related topics near each other, and no label on top of another.

    A spring layout decides the neighbourhoods; then overlapping boxes (a circle and the
    label under it) push each other apart until none touch.
    """
    network = nx.Graph()
    network.add_nodes_from(topic["id"] for topic in topics)
    network.add_weighted_edges_from(edges)
    spring = nx.spring_layout(network, k=2.2 / math.sqrt(len(topics)), iterations=400, seed=7)
    xs, ys = [p[0] for p in spring.values()], [p[1] for p in spring.values()]
    boxes = {}
    for topic in topics:
        x, y = spring[topic["id"]]
        radius = topic_radius(topic["count"])
        boxes[topic["id"]] = [
            (x - min(xs)) / (max(xs) - min(xs)) * WIDTH,
            (y - min(ys)) / (max(ys) - min(ys)) * HEIGHT,
            max(radius, len(topic["label"]) * 3.7) + 5,  # half width
            radius + 13,  # half height, with the label
        ]
    ids = list(boxes)
    for _ in range(3000):
        moved = False
        for i, a in enumerate(ids):
            for b in ids[i + 1 :]:
                p, q = boxes[a], boxes[b]
                overlap_x = p[2] + q[2] - abs(p[0] - q[0])
                overlap_y = p[3] + q[3] - abs(p[1] - q[1])
                if overlap_x <= 0 or overlap_y <= 0:
                    continue
                moved = True
                axis, overlap = (0, overlap_x) if overlap_x < overlap_y else (1, overlap_y)
                push = (overlap / 2 + 0.1) * (1 if p[axis] >= q[axis] else -1)
                p[axis] += push
                q[axis] -= push
        for box in boxes.values():
            box[0] = min(max(box[0], box[2]), WIDTH - box[2])
            box[1] = min(max(box[1], box[3]), HEIGHT - box[3])
        if not moved:
            break
    return {topic_id: (round(box[0]), round(box[1])) for topic_id, box in boxes.items()}


def export() -> dict:
    documents = rag.load_documents()
    lexicon = load_lexicon()
    graph = bg.build_graph(documents, lexicon)
    short = lambda verse: verse[len(bg.CORPUS) :]  # noqa: E731
    order = lambda ref: tuple(map(int, ref.split(".")))  # noqa: E731

    prose, sanskrit = {}, {}
    for document in documents:
        verse_text, prose[document.doc_id] = bg.split_chunk(document.text)
        sanskrit[bg.verse_of(document.doc_id)] = verse_text
    mentions = {doc_id: lexicon.mentions(text) for doc_id, text in prose.items()}

    verses_of: dict[str, list[tuple[float, str]]] = defaultdict(list)
    topics_of: dict[str, list[tuple[float, str]]] = defaultdict(list)
    for verse, concept_id, data in graph.edges(data=True):
        if data["type"] == "MENTIONS":
            verses_of[concept_id].append((data["weight"], verse))
            topics_of[verse].append((data["weight"], concept_id))

    # What each commentator calls each idea, and on how many verses they raise it.
    words: dict[tuple[str, str], Counter] = defaultdict(Counter)
    raised: Counter = Counter()
    for doc_id, found in mentions.items():
        commentator = doc_id.split("::")[1]
        for mention in found:
            words[mention.concept, commentator][mention.form] += 1
        for concept_id in {m.concept for m in found}:
            raised[concept_id, commentator] += 1

    topics = []
    for concept_id, concept in lexicon.concepts.items():
        ranked = sorted(verses_of[concept_id], key=lambda item: (-item[0], order(short(item[1]))))
        readings = []
        # Prefer verses where most commentators name the idea; among those, the strongest.
        full = sorted(ranked[:25], key=lambda item: -len(graph.edges[item[1], concept_id]["by"].split(",")))
        for _, verse in full[:READINGS_PER_TOPIC]:
            quotes = {}
            for commentator in rag.COMMENTATOR_KEYS:
                doc_id = f"{verse}::{commentator}"
                first = next((m for m in mentions.get(doc_id, ()) if m.concept == concept_id), None)
                if first:
                    quotes[commentator] = excerpt(prose[doc_id], first.start, first.end)
            readings.append({"verse": short(verse), "quotes": quotes})
        topics.append(
            {
                "id": concept_id,
                "label": concept["label"],
                "sanskrit": concept["sanskrit"],
                "group": concept["group"],
                "gloss": concept["gloss"],
                "count": len(ranked),
                "verses": [short(verse) for _, verse in ranked[:VERSES_PER_TOPIC]],
                "voices": {
                    commentator: {
                        "verses": raised[concept_id, commentator],
                        "words": words[concept_id, commentator].most_common(WORDS_PER_COMMENTATOR),
                    }
                    for commentator in rag.COMMENTATOR_KEYS
                },
                "readings": readings,
            }
        )

    edges = [
        (a, b, data["weight"], data["shared"])
        for a, b, data in sorted(graph.edges(data=True), key=lambda e: e[:2])
        if data["type"] == "CO_OCCURS"
    ]
    positions = layout(topics, [(a, b, w) for a, b, w, _ in edges])
    for topic in topics:
        topic["x"], topic["y"] = positions[topic["id"]]
        topic["r"] = topic_radius(topic["count"])

    english = {}
    for path in rag.RAW_DATA_DIR.glob("*.json"):
        verse = json.loads(path.read_text(encoding="utf-8"))
        english[verse["_id"]] = re.sub(r"^\s*\d+\.\d+\s*", "", verse["siva"].get("et", "")).strip()
    verses = sorted(topics_of.keys() | sanskrit.keys(), key=lambda v: order(short(v)))
    links = [
        {"from": short(a), "to": short(b), "kind": data["type"], "quotes": data["quotes"]}
        for a, b, data in graph.edges(data=True)
        if data["type"] in bg.LINK_WEIGHTS
    ]
    return {
        "lexicon": lexicon.version,
        "size": [WIDTH, HEIGHT],
        "groups": lexicon.groups,
        "commentators": {
            key: {"name": rag.commentator_name(key), "verses": sum(d.endswith(f"::{key}") for d in prose)}
            for key in rag.COMMENTATOR_KEYS
        },
        "topics": topics,
        "edges": [[a, b, weight, shared] for a, b, weight, shared in edges],
        "verses": [
            {
                "ref": short(verse),
                "sanskrit": sanskrit[verse],
                "english": english[verse],
                "topics": [t for _, t in sorted(topics_of[verse], key=lambda item: (-item[0], item[1]))[:5]],
            }
            for verse in verses
        ],
        "links": sorted(links, key=lambda link: (order(link["from"]), order(link["to"]))),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="compare with the committed file and write nothing")
    args = parser.parse_args()
    data = export()
    if args.check:
        # Positions come from floating-point iteration and may round differently elsewhere.
        committed = json.loads(OUT_PATH.read_text(encoding="utf-8"))
        for side in (data := json.loads(json.dumps(data)), committed):
            for topic in side["topics"]:
                del topic["x"], topic["y"]
        if data != committed:
            raise SystemExit(f"{OUT_PATH.relative_to(ROOT)} is out of date: run python scripts/export_graph.py")
        print("graph.json is up to date")
        return
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"wrote {OUT_PATH.relative_to(ROOT)} ({OUT_PATH.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
