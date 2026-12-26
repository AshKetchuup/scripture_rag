import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "app")]

import pytest

import build_graph
import embeddings as rag
import graph_retrieval as gr
import retrieval


@pytest.fixture(scope="module")
def corpus():
    documents = rag.load_documents()
    return build_graph.build_graph(documents), {d.doc_id: d for d in documents}


def candidates(corpus, question, ranked=()):
    graph, documents = corpus
    filters = retrieval.parse_query_filters(question)
    ids, via = gr.graph_candidates(graph, question, filters, list(ranked), documents, pool=50)
    return ids, via


def verses(ids, count=5):
    return [build_graph.verse_of(i) for i in ids[:count]]


def test_a_concept_the_verses_never_spell_out_is_reached(corpus):
    ids, via = candidates(corpus, "Explain sharanagati")
    assert "BG18.66" in verses(ids)
    assert via[ids[0]] == {"kind": "topic", "id": "surrender", "label": "Surrender"}


def test_silent_without_a_topic(corpus):
    assert candidates(corpus, "What does 2.47 say?") == ([], {})


def test_link_question_leaves_the_verse_it_names(corpus):
    ids, via = candidates(corpus, "Which verses does Ramanuja link 18.46 to?")
    assert ids and "BG18.46" not in verses(ids, 50)
    assert all(i.endswith("::raman") for i in ids)
    assert via[ids[0]]["kind"] == "link" and via[ids[0]]["verse"] == "BG18.46"


def test_commentator_filter_holds_on_topic_questions(corpus):
    ids, _ = candidates(corpus, "What does Shankara say about anger?")
    assert ids and all(i.endswith("::sankar") for i in ids)


def test_chunk_the_other_legs_prefer_stands_for_its_verse(corpus):
    ids, _ = candidates(corpus, "How do I handle anger?", ranked=["BG2.63::siva"])
    assert "BG2.63::siva" in ids


def test_rare_topics_outweigh_common_ones(corpus):
    seeds = gr.topic_seeds(corpus[0], "my mind when I am angry")
    assert seeds["anger"] == 1.0 > seeds["mind"]


def test_expand_one_hop_excludes_the_seeds(corpus):
    reached = gr.expand_one_hop(corpus[0], ["BG12.11"], limit=10)
    assert "BG18.46" in reached and "BG12.11" not in reached


def test_fusion_weight_scales_one_leg():
    plain = retrieval.reciprocal_rank_fusion([["a"], ["b"]])
    assert [score for _, score in plain] == [1 / 61, 1 / 61]
    assert retrieval.reciprocal_rank_fusion([["a"], ["b"]], weights=[1, 2])[0][0] == "b"


def test_link_answers_keep_one_source_per_verse():
    from chat import select_linked_verses

    hits = [{"meta": {"_id": v}} for v in ("BG18.66", "BG18.66", "BG7.14", "BG9.34")]
    assert [h["meta"]["_id"] for h in select_linked_verses(hits, 2)] == ["BG18.66", "BG7.14"]
