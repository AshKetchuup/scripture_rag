"""
Build the scripture graph from the indexed chunks (no model, no API key).

    python src/build_graph.py                # stats, and data/processed/graph.graphml to inspect
    python src/build_graph.py --samples 50   # plus random links per type, to check by hand

The app does not read that file: graph_retrieval.get_graph() builds the same graph in
memory from the same chunks as BM25, so it can never be out of step with the index.
Spec: docs/GRAPH_RETRIEVAL.md.

Nodes   verse "BG2.47" · chunk "BG2.47::raman" · commentator · chapter "ch2" · concept
Edges   MENTIONS    verse -> concept    how strongly the commentaries on a verse name an idea
        CO_OCCURS   concept -> concept  two ideas meet in more verses than chance predicts
        CITES       verse -> verse      a commentator names the Gita and the verse ("Bg. 18.69")
        CITES_BARE  verse -> verse      a commentator gives the number alone ("cf. 3.5")
        SEE_ALSO    verse -> verse      "See Comment under 2.37": discussed there instead
        COMMENTS_ON, BY, IN_CHAPTER     structure
"""

from __future__ import annotations

import argparse
import math
import random
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import networkx as nx

import embeddings as rag
from concepts import Lexicon, load_lexicon

GRAPHML_PATH = rag.REPO_ROOT / "data" / "processed" / "graph.graphml"
CORPUS = "BG"  # id prefix; the next scripture brings its own

LINK_WEIGHTS = {"CITES": 1.0, "CITES_BARE": 0.8, "SEE_ALSO": 0.5}  # strongest first
STRUCTURE_WEIGHTS = {"COMMENTS_ON": 0.6, "BY": 0.6, "IN_CHAPTER": 0.2}

# ---- MENTIONS ----
TF_SATURATION = 1.2  # BM25's k1: the fifth "anger" in a commentary adds little to the first
TF_LENGTH_PENALTY = 0.6  # BM25's b: a 5,000-word commentary mentions everything once
VERSE_BONUS = 0.35  # the Sanskrit verse itself uses the word, not only its commentators
MIN_COMMENTATORS = 2  # without the Sanskrit word, one commentator's aside is not enough
MIN_SALIENCE = 0.18
# ---- CO_OCCURS ----
MIN_SHARED_VERSES = 5
MIN_NPMI = 0.12
MAX_NEIGHBOURS = 6

# ---------------------------------------------------------------------------- text


def verse_of(doc_id: str) -> str:
    return doc_id.split("::", 1)[0]


VERSE_END_RE = re.compile(r"\|\|\s*\d+\s*[-\u2013]\s*\d+\s*\|\|")
# Sivananda's notes open with a Sanskrit word list ("कर्मणि in work? एव only? ...") that
# ends at the word "Commentary". It glosses every word of the verse, so it names no topic.
WORD_GLOSS_RE = re.compile(r"\d+\.\d+\s*[\u0900-\u097F].*?(?:Commentary|$)", re.DOTALL)


def split_chunk(text: str) -> tuple[str, str]:
    """An indexed chunk -> (romanised verse, commentator's prose)."""
    end = VERSE_END_RE.search(text)
    if end is None:
        return "", text
    verse_lines = text[: end.start()].split("\n")[3:]  # after the id, chapter and verse lines
    return "\n".join(verse_lines).strip(), WORD_GLOSS_RE.sub("", text[end.end() :]).strip()


# ---------------------------------------------------------------------------- verse links

_REF = r"(\d{1,2})\s*[.:]\s*(\d{1,3})(?![\d.]*\d)"
# "Bg. 18.69", "BG 2.47", "Gita 2.47", "Bhagavad-gītā (2.59)"
GITA_REF_RE = re.compile(rf"\b(?:bg|(?:bhagavad[\s-]*)?g[iī]t[aā])\b\.?\s*\(?\s*{_REF}", re.IGNORECASE)
SEE_ALSO_RE = re.compile(rf"see\s+(?:the\s+)?comments?\s+(?:under|on|at)\s*{_REF}", re.IGNORECASE)
# "the commentary starts from 2.10" sits on 56 verses of chapters 1-2 and links none of them.
STARTS_FROM_RE = re.compile(rf"commentary\s+(?:starts|begins)\s+(?:from|with)\s*{_REF}", re.IGNORECASE)
RANGE_RE = re.compile(r"(\d{1,2})\.(\d{1,3})\s*[-\u2013]\s*(?:\d{1,2}\.)?(\d{1,3})")
# "Br. 3.8.10", "Ch.6. 1. 4": three numbers are book, chapter and verse of another work.
THREE_PART_RE = re.compile(r"\d+\s*\.\s*\d+\s*\.\s*\d+(?:\s*\.\s*\d+)*")
BARE_REF_RE = re.compile(rf"(?<![\d.]){_REF.replace('[.:]', '[.]')}")

# A number right after a short abbreviation ("Sve. U.,", "V. P.,") or another work's name
# belongs to that work. Words that introduce a cross-reference are exempt.
OTHER_WORK_RE = re.compile(
    r"\b(?!(?:cf|see|vide|ch|chap|verse|v|vv|sloka)\b)[^\W\d_]{1,5}\.[\s,]*(?:[^\W\d_]\.[\s,]*)*\(?$"
    r"|\b[ivx]+,\s*$"  # "SV, I, i, 2.23"
    r"|(?:[ou]pani(?:sh|s|ṣ)ads?|up|aranyaka|pur[aā][nṇ]a|s[uū]tras?|bh[aā]rata|bh[aā]gavata(?:m)?|sa[mṁṃ]hit[aā]"
    r"|r[aā]m[aā]ya[nṇ]a|sm[rṛ]ti|[sś]ruti)[\s,(]*$",
    re.IGNORECASE,
)
HEADER_CHARS = 40  # a number this close to the start is the passage's own heading
QUOTE_CHARS = 150


@dataclass(frozen=True)
class Link:
    kind: str
    target: str
    quote: str  # the commentator's words leading up to the reference


def _quote(text: str, start: int, end: int) -> str:
    left = max(0, start - QUOTE_CHARS)
    if left:
        left = text.find(" ", left) + 1
    return re.sub(r"\s+", " ", text[left : min(len(text), end + 1)]).strip()


def extract_links(prose: str, source_verse: str, known_verses: set[str]) -> list[Link]:
    """Links from one commentary to other verses, at most one per target (the strongest)."""
    found: dict[str, Link] = {}
    claimed = [m.span() for pattern in (STARTS_FROM_RE, RANGE_RE, THREE_PART_RE) for m in pattern.finditer(prose)]

    def accept(kind: str, match: re.Match) -> None:
        target = f"{CORPUS}{int(match[1])}.{int(match[2])}"
        claimed.append(match.span())
        if target in known_verses and target != source_verse and target not in found:
            found[target] = Link(kind, target, _quote(prose, match.start(1), match.end(2)))

    for match in GITA_REF_RE.finditer(prose):
        accept("CITES", match)
    for match in SEE_ALSO_RE.finditer(prose):
        accept("SEE_ALSO", match)
    for match in BARE_REF_RE.finditer(prose):
        if match.start() < HEADER_CHARS or any(a <= match.start() < b for a, b in claimed):
            continue
        if OTHER_WORK_RE.search(prose[max(0, match.start() - 24) : match.start()]):
            continue
        accept("CITES_BARE", match)
    return list(found.values())


def add_links(graph: nx.DiGraph, documents: list[rag.Document]) -> None:
    known = {verse_of(d.doc_id) for d in documents}
    kinds = list(LINK_WEIGHTS)
    for document in documents:
        source, commentator = verse_of(document.doc_id), document.metadata["commentator"]
        for link in extract_links(split_chunk(document.text)[1], source, known):
            edge = graph.get_edge_data(source, link.target)
            if edge is None:
                graph.add_edge(source, link.target, type=link.kind, by=commentator, quotes={commentator: link.quote})
            else:
                edge["quotes"][commentator] = link.quote
                edge["by"] = ",".join(sorted(edge["quotes"]))
                edge["type"] = min(edge["type"], link.kind, key=kinds.index)
            edge = graph.edges[source, link.target]
            edge["weight"] = LINK_WEIGHTS[edge["type"]]


# ---------------------------------------------------------------------------- concepts


def add_concepts(graph: nx.DiGraph, documents: list[rag.Document], lexicon: Lexicon) -> None:
    """MENTIONS edges, weighted 0 to 1 by how much a verse and its commentators dwell on an idea.

    Each commentator contributes a BM25-style saturated count, and the five are AVERAGED:
    an idea all five discuss outranks one that a single long commentary repeats.
    """
    for concept_id, concept in lexicon.concepts.items():
        graph.add_node(
            concept_id, type="concept", label=concept["label"], sanskrit=concept["sanskrit"], group=concept["group"]
        )

    prose = {d.doc_id: split_chunk(d.text)[1] for d in documents}
    mean_length = sum(map(len, prose.values())) / len(prose)
    commentators = {d.metadata["commentator"] for d in documents}
    by_verse: dict[str, list[rag.Document]] = defaultdict(list)
    for document in documents:
        by_verse[verse_of(document.doc_id)].append(document)

    for verse, chunks in by_verse.items():
        strength: dict[str, float] = defaultdict(float)
        named_by: dict[str, set[str]] = defaultdict(set)
        for chunk in chunks:
            text = prose[chunk.doc_id]
            norm = TF_SATURATION * (1 - TF_LENGTH_PENALTY + TF_LENGTH_PENALTY * len(text) / mean_length)
            for concept_id, count in Counter(m.concept for m in lexicon.mentions(text)).items():
                strength[concept_id] += count / (count + norm) / len(commentators)
                named_by[concept_id].add(chunk.metadata["commentator"])
        in_verse = lexicon.in_verse(split_chunk(chunks[0].text)[0])
        for concept_id, value in strength.items():
            sanskrit = concept_id in in_verse
            salience = value + VERSE_BONUS * sanskrit
            if salience >= MIN_SALIENCE and (sanskrit or len(named_by[concept_id]) >= MIN_COMMENTATORS):
                graph.add_edge(
                    verse, concept_id, type="MENTIONS", weight=round(min(salience, 1.0), 4),
                    by=",".join(sorted(named_by[concept_id])), in_verse=sanskrit,
                )


def add_concept_neighbours(graph: nx.DiGraph) -> None:
    """CO_OCCURS edges by normalised pointwise mutual information over shared verses.

    Raw overlap would link everything to "action", which is in a third of the Gita. NPMI
    asks how much more often two ideas meet than their own frequencies predict.
    """
    verses: dict[str, set[str]] = defaultdict(set)
    for verse, concept_id, data in graph.edges(data=True):
        if data["type"] == "MENTIONS":
            verses[concept_id].add(verse)
    total = sum(1 for _, data in graph.nodes(data=True) if data["type"] == "verse")

    ranked: dict[str, list[tuple[float, str, int]]] = defaultdict(list)
    ids = sorted(verses)
    for i, a in enumerate(ids):
        for b in ids[i + 1 :]:
            shared = len(verses[a] & verses[b])
            if shared < MIN_SHARED_VERSES:
                continue
            p = shared / total
            npmi = math.log(p * total * total / (len(verses[a]) * len(verses[b]))) / -math.log(p)
            if npmi >= MIN_NPMI:
                ranked[a].append((npmi, b, shared))
                ranked[b].append((npmi, a, shared))
    for concept_id, neighbours in ranked.items():
        for npmi, other, shared in sorted(neighbours, reverse=True)[:MAX_NEIGHBOURS]:
            source, target = sorted((concept_id, other))
            graph.add_edge(source, target, type="CO_OCCURS", weight=round(npmi, 4), shared=shared)


# ---------------------------------------------------------------------------- whole graph


def build_graph(documents: list[rag.Document] | None = None, lexicon: Lexicon | None = None) -> nx.DiGraph:
    documents = documents if documents is not None else rag.load_documents()
    lexicon = lexicon or load_lexicon()
    graph = nx.DiGraph(corpus=CORPUS, lexicon=lexicon.version)
    for document in documents:
        verse, commentator = verse_of(document.doc_id), document.metadata["commentator"]
        chapter = int(document.metadata["chapter"])
        graph.add_node(verse, type="verse", corpus=CORPUS, ref=verse[len(CORPUS) :], chapter=chapter)
        graph.add_node(f"ch{chapter}", type="chapter")
        graph.add_node(commentator, type="commentator", name=rag.commentator_name(commentator))
        graph.add_node(document.doc_id, type="chunk", commentator=commentator)
        for source, target, kind in (
            (document.doc_id, verse, "COMMENTS_ON"),
            (document.doc_id, commentator, "BY"),
            (verse, f"ch{chapter}", "IN_CHAPTER"),
        ):
            graph.add_edge(source, target, type=kind, weight=STRUCTURE_WEIGHTS[kind])
    add_links(graph, documents)
    add_concepts(graph, documents, lexicon)
    add_concept_neighbours(graph)
    return graph


def save_graph(graph: nx.DiGraph, path: Path = GRAPHML_PATH) -> None:
    """GraphML for Gephi and friends. It holds only scalars, so the quotes stay behind."""
    flat = graph.copy()
    for _, _, data in flat.edges(data=True):
        data.pop("quotes", None)
    path.parent.mkdir(parents=True, exist_ok=True)
    nx.write_graphml(flat, path)


def stats(graph: nx.DiGraph) -> str:
    nodes = Counter(data["type"] for _, data in graph.nodes(data=True))
    edges = Counter(data["type"] for _, _, data in graph.edges(data=True))
    cited = Counter(target for _, target, data in graph.edges(data=True) if data["type"] in LINK_WEIGHTS)
    return f"nodes: {dict(nodes)}\nedges: {dict(edges)}\nmost linked-to verses: {cited.most_common(8)}"


def print_samples(graph: nx.DiGraph, count: int) -> None:
    generator = random.Random(0)
    for kind in LINK_WEIGHTS:
        links = [(s, t, d) for s, t, d in graph.edges(data=True) if d["type"] == kind]
        print(f"\n== {kind}: {len(links)} ==")
        for source, target, data in generator.sample(links, min(count, len(links))):
            for commentator, quote in data["quotes"].items():
                print(f"{source} -> {target} [{commentator}] {quote}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=int, default=0, help="print N random links of each type")
    parser.add_argument("--out", type=Path, default=GRAPHML_PATH)
    args = parser.parse_args()
    graph = build_graph()
    save_graph(graph, args.out)
    print(stats(graph))
    if args.samples:
        print_samples(graph, args.samples)


if __name__ == "__main__":
    main()
