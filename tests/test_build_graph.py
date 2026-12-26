import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest

import build_graph as bg
import embeddings as rag
from concepts import extract_concepts, load_lexicon

KNOWN = {f"BG{chapter}.{verse}" for chapter in range(1, 19) for verse in range(1, 79)}
PAD = "x" * 60 + " "


def links(text, source="BG2.47"):
    return {link.target: link.kind for link in bg.extract_links(PAD + text, source, KNOWN)}


@pytest.mark.parametrize("text", ["(Bg. 18.69)", "in the Bhagavad-gītā (18.69) it is said", "(Gita 18. 69)"])
def test_a_named_gita_reference_is_a_citation(text):
    assert links(text) == {"BG18.69": "CITES"}


def test_a_bare_number_is_a_weaker_citation():
    assert links("(see 3.28); and also (cf. 3.5)") == {"BG3.28": "CITES_BARE", "BG3.5": "CITES_BARE"}


@pytest.mark.parametrize("text", [
    "(V. P., 1.17.39)", "(Sve. U., 6.7)", "( Praśna Upaniṣad 4.9)", "the Mundaka Upanishad (3.17)",
    "(Kathopanishad 5.15", "(Br. 3.8.10)", "(Ch.6. 1. 4)", "(SV, I, i, 2.23)",
])
def test_another_scripture_is_not_a_gita_link(text):
    assert links(text) == {}


def test_navigation_notes():
    assert links("See Comment under 2.6") == {"BG2.6": "SEE_ALSO"}
    assert links("The commentary starts from 2.10.") == {}
    assert links("4.29 - 4.30 Other Karma Yogins") == {}


def test_self_and_unknown_verses_are_dropped():
    assert links("(Bg. 2.47) and (Bg. 17.99)") == {}


def test_a_link_keeps_the_words_that_make_it():
    link = bg.extract_links(PAD + "as in 'Resort to Me alone' (18.66), he", "BG2.47", KNOWN)[0]
    assert "Resort to Me alone" in link.quote


def test_longest_phrase_wins():
    assert dict(extract_concepts("the path of karma-yoga")) == {"karma_yoga": 1}
    assert extract_concepts("nishkama karma", query=True).keys() == {"desireless_action"}


def test_diacritics_do_not_matter():
    assert extract_concepts("śaraṇāgati") == extract_concepts("saranagati") != {}


def test_everyday_words_match_questions_but_never_the_corpus():
    assert "temperance" in extract_concepts("I am burnout", query=True)
    assert "temperance" not in extract_concepts("I am burnout")


def test_sivananda_word_gloss_is_not_read_as_commentary():
    chunk = "BG2.47\n2\n47\nkarmaṇyeva ||2-47||\n2.47 Thy right is to work.\n2.47 क्रोधः anger? मा not?Commentary On peace."
    verse, prose = bg.split_chunk(chunk)
    assert verse == "karmaṇyeva"
    assert "On peace" in prose and "anger" not in prose


def test_lexicon_is_well_formed():
    lexicon = load_lexicon()
    for concept in lexicon.concepts.values():
        assert concept["group"] in lexicon.groups
        assert concept["forms"] and concept["stems"] and concept["gloss"]


@pytest.fixture(scope="module")
def graph():
    return bg.build_graph(rag.load_documents())


def test_real_graph_has_the_edges_it_exists_for(graph):
    assert graph["BG18.66"]["surrender"]["type"] == "MENTIONS"
    assert graph["BG16.21"]["anger"]["weight"] > graph["BG16.12"]["anger"]["weight"]
    assert graph["BG12.11"]["BG18.46"]["by"] == "prabhu,raman"
    assert max(d for n, d in graph.degree() if n.startswith("BG") and "::" not in n) < 60


def test_every_concept_reaches_some_verse(graph):
    assert [c for c in load_lexicon().concepts if graph.in_degree(c) == 0] == []


def test_graphml_round_trip(graph, tmp_path):
    import networkx as nx

    path = tmp_path / "graph.graphml"
    bg.save_graph(graph, path)
    loaded = nx.read_graphml(path)
    assert loaded.number_of_edges() == graph.number_of_edges()
    assert loaded["BG12.11"]["BG18.46"]["weight"] == 1.0
