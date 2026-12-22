"""
Build the structural + citation graph from the raw corpus (no index, no model, no keys).

Plumbing only. Traversal, scoring and the concept lexicon live in graph_retrieval.py and
are the owner's (AGENTS.md). Spec: docs/GRAPH_RETRIEVAL.md, plan: the Graph RAG plan.

Ids reuse the index ids: chunk "BG2.47::raman", verse node "BG2.47" (chunk id up to "::").

    python src/build_graph.py            # writes data/processed/graph.graphml + a stats report
    python src/build_graph.py --samples 50   # also prints N random edges per type to hand-check
"""

from __future__ import annotations

import argparse
import random
import re
from collections import Counter, defaultdict

import networkx as nx

import embeddings as rag

GRAPHML_PATH = rag.REPO_ROOT / "data" / "processed" / "graph.graphml"
EXTRACTION_VERSION = "cites-v1"

W_CITES, W_CITES_BARE, W_SEE_ALSO, W_COMMENTS_ON, W_IN_CHAPTER = 1.0, 0.5, 0.3, 0.6, 0.2

# Explicit Gita reference: "Bg. 18.69", "BG 2.47", "Gita 2.47", "Bhagavad-gita 2.47".
GITA_REF_RE = re.compile(
    r"\b(?:bg|bhagavad[\s-]*g[iī]t[aā]|g[iī]t[aā])\b\.?\s*\(?\s*(\d{1,2})\s*[.:]\s*(\d{1,3})\b",
    re.IGNORECASE,
)
# Navigation notes: pointers between verses, not meaning.
SEE_ALSO_RE = re.compile(
    r"(?:see\s+comments?\s+(?:under|on|at)|commentary\s+(?:starts|begins)\s+from|"
    r"commentary\s+on\s+this\s+(?:sloka|verse)\s+(?:is|starts)[^.]{0,20}?)\s*(\d{1,2})\s*[.:]\s*(\d{1,3})",
    re.IGNORECASE,
)
# Any chapter.verse number pair, for the bare (unprefixed) candidates.
BARE_REF_RE = re.compile(r"(?<![\d.])(\d{1,2})\s*\.\s*(\d{1,3})(?![\d.])")
RANGE_RE = re.compile(r"(\d{1,2})\.(\d{1,3})\s*[-\u2013]\s*(?:\d{1,2}\.)?(\d{1,3})")
# A bare ref right after a short abbreviation ("Sve. U.,", "Sv.", "V. P.,") belongs to
# another work. Words that introduce a Gita cross-reference are exempt.
OTHER_WORK_BEFORE_RE = re.compile(r"\b(?!(?:cf|see|vide|ch|chap|verse|v|vv|sloka)\b)[A-Za-z]{1,5}\.[\s,]*(?:[A-Za-z]\.[\s,]*)*$", re.IGNORECASE)
OTHER_WORK_NAME_RE = re.compile(r"(?:upani[sṣ]ad|pur[aā][nṇ]a|s[uū]tra|bh[aā]rata|r[aā]m[aā]ya[nṇ]a)[\s,(]*$", re.IGNORECASE)
HEADER_CHARS = 40  # a bare ref this close to the commentary start is a section marker


def verse_node(verse_id: str) -> str:
    return verse_id.split("::", 1)[0]


def commentary_of(doc: rag.Document) -> str:
    """Commentary text only: the verse's own transliteration is not a citation source."""
    return doc.text.split("||", 1)[-1] if "||" in doc.text else doc.text


def extract_refs(text: str, source_verse: str, known: set[str]) -> list[tuple[str, str]]:
    """Return (edge_type, target_verse_id) pairs found in one commentary text."""
    found: dict[str, str] = {}
    claimed: list[tuple[int, int]] = []

    def accept(kind: str, m: re.Match) -> None:
        target = f"BG{int(m[1])}.{int(m[2])}"
        if target in known and target != source_verse:
            found.setdefault(target, kind)
        claimed.append(m.span())

    for m in GITA_REF_RE.finditer(text):
        accept("CITES", m)
    for m in SEE_ALSO_RE.finditer(text):
        accept("SEE_ALSO", m)
    for m in RANGE_RE.finditer(text):
        claimed.append(m.span())  # range headings are structure, not citations
    for m in BARE_REF_RE.finditer(text):
        if m.start() < HEADER_CHARS or any(a <= m.start() < b for a, b in claimed):
            continue
        before = text[max(0, m.start() - 24) : m.start()]
        if OTHER_WORK_BEFORE_RE.search(before[-14:]) or OTHER_WORK_NAME_RE.search(before):
            continue
        accept("CITES_BARE", m)
    return [(kind, tgt) for tgt, kind in found.items()]


def build_graph(documents: list[rag.Document] | None = None) -> nx.DiGraph:
    documents = documents if documents is not None else rag.load_documents()
    g = nx.DiGraph(extraction_version=EXTRACTION_VERSION, corpus="BG")
    known = {verse_node(d.doc_id) for d in documents}

    for d in documents:
        v, commentator = verse_node(d.doc_id), d.metadata["commentator"]
        ch = str(d.metadata["chapter"])
        g.add_node(v, type="verse", corpus="BG", ref=v[2:], chapter=ch)
        g.add_node(f"ch{ch}", type="chapter")
        g.add_node(commentator, type="commentator", name=rag.COMMENTATOR_NAMES.get(commentator, commentator))
        g.add_node(d.doc_id, type="chunk", commentator=commentator)
        g.add_edge(d.doc_id, v, type="COMMENTS_ON", weight=W_COMMENTS_ON)
        g.add_edge(d.doc_id, commentator, type="BY", weight=W_COMMENTS_ON)
        g.add_edge(v, f"ch{ch}", type="IN_CHAPTER", weight=W_IN_CHAPTER)

    weights = {"CITES": W_CITES, "CITES_BARE": W_CITES_BARE, "SEE_ALSO": W_SEE_ALSO}
    rank = {"CITES": 0, "CITES_BARE": 1, "SEE_ALSO": 2}
    agg: dict[tuple[str, str], dict] = {}
    for d in documents:
        src = verse_node(d.doc_id)
        for kind, tgt in extract_refs(commentary_of(d), src, known):
            e = agg.setdefault((src, tgt), {"type": kind, "by": set()})
            if rank[kind] < rank[e["type"]]:
                e["type"] = kind
            e["by"].add(d.metadata["commentator"])
    for (src, tgt), e in agg.items():
        g.add_edge(src, tgt, type=e["type"], weight=weights[e["type"]], by=",".join(sorted(e["by"])))
    return g


def save_graph(graph: nx.DiGraph, path=GRAPHML_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    nx.write_graphml(graph, path)


def load_graph(path=GRAPHML_PATH) -> nx.DiGraph:
    return nx.read_graphml(path)


def stats(graph: nx.DiGraph) -> str:
    nodes = Counter(d["type"] for _, d in graph.nodes(data=True))
    edges = Counter(d["type"] for _, _, d in graph.edges(data=True))
    inbound = Counter(t for _, t, d in graph.edges(data=True) if d["type"].startswith(("CITES", "SEE")))
    lines = [f"nodes: {dict(nodes)}", f"edges: {dict(edges)}", f"top inbound reference hubs: {inbound.most_common(8)}"]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=0, help="print N random edges per reference type")
    ap.add_argument("--out", default=str(GRAPHML_PATH))
    args = ap.parse_args()
    docs = rag.load_documents()
    g = build_graph(docs)
    from pathlib import Path

    save_graph(g, Path(args.out))
    print(stats(g))
    if args.samples:
        texts = {verse_node(d.doc_id): [] for d in docs}
        for d in docs:
            texts[verse_node(d.doc_id)].append(commentary_of(d))
        by_type = defaultdict(list)
        for s, t, d in g.edges(data=True):
            if d["type"] in ("CITES", "CITES_BARE", "SEE_ALSO"):
                by_type[d["type"]].append((s, t, d["by"]))
        rnd = random.Random(0)
        for kind, items in by_type.items():
            print(f"\n== {kind} ({len(items)} edges), sample ==")
            for s, t, by in rnd.sample(items, min(args.samples, len(items))):
                ref = t[2:]
                snippet = ""
                for txt in texts[s]:
                    i = txt.find(ref)
                    if i >= 0:
                        snippet = txt[max(0, i - 50) : i + len(ref) + 20].replace("\n", " ")
                        break
                print(f"{s} -> {t} [{by}] ...{snippet}...")


if __name__ == "__main__":
    main()
