from __future__ import annotations

import embeddings as rag

GRAPH_PATH = rag.REPO_ROOT / "data" / "processed" / "graph.gpickle"

CONCEPT_LEXICON: dict[str, list[str]] = {}


def extract_concepts(text: str, lexicon: dict[str, list[str]] = CONCEPT_LEXICON) -> set[str]:
    raise NotImplementedError


def build_graph(collection):
    raise NotImplementedError


def save_graph(graph, path=GRAPH_PATH) -> None:
    raise NotImplementedError


def load_graph(path=GRAPH_PATH):
    raise NotImplementedError


def expand_one_hop(graph, seed_verse_ids: list[str], limit: int) -> list[str]:
    raise NotImplementedError


def retrieve_graph(collection, query: str, top_k: int = rag.RETRIEVAL_TOP_K) -> list[dict]:
    raise NotImplementedError
