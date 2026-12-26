"""
Graph retrieval: the third leg beside dense and BM25.

The other two legs ask "which chunks look like this question?". This one asks "which
verses are CONNECTED to what the question is about?", and starts from two kinds of seed:

    topics   ideas the question names, in any wording the lexicon knows. "Explain
             sharanagati" reaches BG18.66 through the topic Surrender, though the word
             is in neither the verse nor the question's nearest neighbours.
    verses   for a question about links ("what does Ramanuja connect 18.66 to?") the
             verse it names; otherwise, faintly, what the other legs already found.

From the seeds it walks at most two edges, fading at each step, and ranks the verses it
passes. The leg stays silent when the question names no topic and asks for no links, so
a plain "BG 2.47" is answered exactly as before.

    GRAPH_LEG_WEIGHT  this leg's vote in the fusion; dense and BM25 have 1.0 each
"""

from __future__ import annotations

import math
import os
import re
from collections import defaultdict

import networkx as nx

import embeddings as rag
import retrieval
from build_graph import CORPUS, LINK_WEIGHTS, build_graph, verse_of
from concepts import extract_concepts

GRAPH_LEG_WEIGHT = float(os.getenv("GRAPH_LEG_WEIGHT", "1.0"))
DECAY = 0.5  # each step away from a seed halves the evidence
MAX_HOPS = 2  # at three hops a graph this small connects nearly everything
VERSE_SEEDS = 10  # how many verses from the other legs also seed the walk
VERSE_SEED_WEIGHT = 0.3  # against 1.0 for a topic the question names
WALKED = {"MENTIONS", "CO_OCCURS", *LINK_WEIGHTS}

# "what does X link 18.66 to?", "which verses are related to 2.47?"
LINK_QUESTION_RE = re.compile(
    r"\b(?:link(?:s|ed)?|connect(?:s|ed|ions?)?|relat(?:e|es|ed|ion)|cross[\s-]?refer\w*|refers?|"
    r"cit(?:e|es|ed|ations?)|quot(?:e|es|ed)|elsewhere|similar|parallels?|other\s+verses?)\b",
    re.IGNORECASE,
)

_graph: nx.DiGraph | None = None
_graph_signature: tuple | None = None


def get_graph(collection=None) -> nx.DiGraph:
    """The graph over the indexed chunks, built on first use (about 3s) and then kept."""
    global _graph, _graph_signature
    _, documents = retrieval.get_bm25_index(collection)
    signature = (id(documents), len(documents))
    if _graph is None or _graph_signature != signature:
        _graph, _graph_signature = build_graph(documents), signature
    return _graph


def is_link_question(question: str, filters: dict) -> bool:
    """Asks which other verses ONE verse is tied to, so the answer lies outside its filter."""
    return "verse" in filters and bool(LINK_QUESTION_RE.search(question))


def topic_seeds(graph: nx.DiGraph, question: str) -> dict[str, float]:
    """Topics the question names, weighted so that a rare topic outranks a common one.

    "How do I control my mind when I am angry" names The mind (200 verses) and Anger
    (19). The second says far more about which verses are wanted.
    """
    verses = sum(1 for _, data in graph.nodes(data=True) if data["type"] == "verse")
    seeds = {}
    for concept_id in extract_concepts(question, query=True):
        mentioned_in = sum(1 for _, _, d in graph.in_edges(concept_id, data=True) if d["type"] == "MENTIONS")
        if mentioned_in:
            seeds[concept_id] = math.log(1 + verses / mentioned_in)
    strongest = max(seeds.values(), default=1.0)
    return {concept_id: weight / strongest for concept_id, weight in seeds.items()}


def neighbours(graph: nx.DiGraph, node: str) -> list[tuple[str, dict]]:
    """Walkable edges in both directions: a citation is evidence for either verse."""
    edges = [(target, data) for _, target, data in graph.out_edges(node, data=True)]
    edges += [(source, data) for source, _, data in graph.in_edges(node, data=True)]
    return [(other, data) for other, data in edges if data["type"] in WALKED]


def walk(
    graph: nx.DiGraph, seeds: dict[str, float], hops: int = MAX_HOPS
) -> tuple[dict[str, float], dict[str, tuple[str, dict]]]:
    """Spread each seed's weight along edges. Returns (score per node, strongest way in).

        step = weight(from) * DECAY * edge_weight / sqrt(degree(from))

    The square root damps hubs: a topic in 200 verses says little about any one of them.
    Without it the biggest topics and the most-cited verses win every question.
    """
    scores: dict[str, float] = defaultdict(float)
    way_in: dict[str, tuple[float, str, dict]] = {}
    frontier = dict(seeds)
    for _ in range(hops):
        reached: dict[str, float] = defaultdict(float)
        for node, weight in frontier.items():
            edges = neighbours(graph, node)
            for other, data in edges:
                step = weight * DECAY * data["weight"] / math.sqrt(len(edges))
                reached[other] += step
                if step > way_in.get(other, (0.0,))[0]:
                    way_in[other] = (step, node, data)
        for node, score in reached.items():
            scores[node] += score
        frontier = reached
    return dict(scores), {node: (source, data) for node, (_, source, data) in way_in.items()}


def expand_one_hop(graph: nx.DiGraph, seed_verse_ids: list[str], limit: int) -> list[str]:
    """Verses one citation away from the seeds, best first, without the seeds."""
    links_only = graph.edge_subgraph(
        (s, t) for s, t, data in graph.edges(data=True) if data["type"] in LINK_WEIGHTS
    )
    seeds = {verse: 1.0 for verse in seed_verse_ids if verse in links_only}
    scores, _ = walk(links_only, seeds, hops=1)
    ranked = sorted((v for v in scores if v not in seeds), key=lambda v: (-scores[v], v))
    return ranked[:limit]


def describe_way_in(graph: nx.DiGraph, source: str, data: dict) -> dict:
    """Why a verse is here, in the shape the UI shows beside the source."""
    if data["type"] in LINK_WEIGHTS:
        return {"kind": "link", "verse": source, "by": data["by"].split(",")}
    return {"kind": "topic", "id": source, "label": graph.nodes[source]["label"]}


def graph_candidates(
    graph: nx.DiGraph,
    question: str,
    filters: dict,
    ranked_ids: list[str],
    documents_by_id: dict[str, rag.Document],
    pool: int,
) -> tuple[list[str], dict[str, dict]]:
    """Graph leg: ranked chunk ids, and why each one is there.

    `ranked_ids` is the fused order of the other legs. It seeds the walk, and picks which
    commentary represents a verse: the walk scores verses, but fusion works on chunks, and
    the chunk the other legs already prefer is the one that answers the question.
    """
    if is_link_question(question, filters):
        origin = f"{CORPUS}{filters['chapter']}.{filters['verse']}"
        if origin not in graph:
            return [], {}
        # The question is about OTHER verses, so its verse is a seed and not a filter.
        filters = {field: value for field, value in filters.items() if field == "commentator"}
        verses = expand_one_hop(graph, [origin], limit=pool)
        way_in = {v: (origin, graph.get_edge_data(origin, v) or graph.get_edge_data(v, origin)) for v in verses}
        named = filters.get("commentator")
        named = {named} if isinstance(named, str) else set(named or rag.COMMENTATOR_KEYS)
        # "What does RAMANUJA link it to": only the links that commentator drew. Their own
        # commentary stands for the verse, because it is the one that spells out the link.
        drawn_by = {v: [c for c in way_in[v][1]["by"].split(",") if c in named] for v in verses}
        verses = [v for v in verses if drawn_by[v]]
        preferred = {v: f"{v}::{drawn_by[v][0]}" for v in verses}
    else:
        seeds = topic_seeds(graph, question)
        if not seeds:
            return [], {}
        seed_verses = list(dict.fromkeys(verse_of(doc_id) for doc_id in ranked_ids))[:VERSE_SEEDS]
        for rank, verse in enumerate(seed_verses, start=1):
            seeds[verse] = VERSE_SEED_WEIGHT / rank
        scores, way_in = walk(graph, seeds)
        verses = sorted(
            (node for node in scores if graph.nodes[node]["type"] == "verse"), key=lambda v: (-scores[v], v)
        )

        preferred = {}
        for doc_id in ranked_ids:
            preferred.setdefault(verse_of(doc_id), doc_id)

    chunk_ids, via = [], {}
    for verse in verses:
        chunk_id = preferred.get(verse)
        if chunk_id not in documents_by_id:
            chunk_id = _longest_chunk(verse, filters, documents_by_id)
        if chunk_id is None or not retrieval.matches_filters(documents_by_id[chunk_id].metadata, filters):
            continue
        chunk_ids.append(chunk_id)
        via[chunk_id] = describe_way_in(graph, *way_in[verse])
        if len(chunk_ids) >= pool:
            break
    return chunk_ids, via


def _longest_chunk(verse: str, filters: dict, documents_by_id: dict[str, rag.Document]) -> str | None:
    """The fullest commentary on a verse no other leg found: often four of five are one line."""
    ids = (f"{verse}::{commentator}" for commentator in rag.COMMENTATOR_KEYS)
    allowed = [i for i in ids if i in documents_by_id and retrieval.matches_filters(documents_by_id[i].metadata, filters)]
    return max(allowed, key=lambda i: len(documents_by_id[i].text), default=None)


def retrieve_graph(
    collection,
    query: str,
    top_k: int = rag.RETRIEVAL_TOP_K,
    question: str | None = None,
    context: str | None = None,
) -> list[dict]:
    """Hybrid retrieval with the graph as a third leg. Same arguments and hits as retrieve_hybrid."""
    return retrieval.retrieve_hybrid(collection, query, top_k, question=question, context=context, use_graph=True)
