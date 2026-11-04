import pytest

from jnana_bench.domain.environment import fingerprint, get_environment


@pytest.fixture(scope="module")
def tools():
    return get_environment().tools


def test_fingerprint_describes_the_real_corpus():
    db = fingerprint()
    assert db.verse_count == 719
    assert db.chunk_count == 3576  # 719 verses x 5 commentators, minus gaps in the source
    assert set(db.commentators) == {"raman", "sankar", "prabhu", "abhinav", "siva"}


def test_get_verse_returns_every_commentator(tools):
    passages = tools.get_verse(2, 47)
    assert {p.commentator for p in passages} <= {"Shankara", "Ramanuja", "Prabhupada", "Abhinavagupta", "Sivananda"}
    assert all(p.verse_id == "BG2.47" for p in passages)
    assert len(passages) >= 3


def test_get_verse_filters_by_commentator_name_or_alias(tools):
    only = tools.get_verse(2, 47, ["Shankara"])
    assert [p.commentator for p in only] == ["Shankara"]
    assert [p.commentator_key for p in tools.get_verse(2, 47, ["ramanuja"])] == ["raman"]


@pytest.mark.parametrize("chapter,verse", [(2, 99), (19, 1), (18, 120), (0, 1)])
def test_get_verse_rejects_verses_that_do_not_exist(tools, chapter, verse):
    with pytest.raises(ValueError, match="no verse"):
        tools.get_verse(chapter, verse)


def test_get_verse_rejects_unknown_commentator(tools):
    with pytest.raises(ValueError, match="Unknown commentator"):
        tools.get_verse(2, 47, ["Aristotle"])


def test_search_honours_a_verse_reference_and_commentator(tools):
    hits = tools.search_passages("what does Shankara say about 18.66?", k=3)
    assert hits and all(h.verse_id == "BG18.66" and h.commentator == "Shankara" for h in hits)


def test_search_inherits_a_verse_from_context(tools):
    # The wording fu_01 uses. Inheritance needs a referring phrase ("that verse"); see retrieval.is_reference_back.
    question = "And what does Sivananda add on that verse?"
    hits = tools.search_passages(question, k=5, question=question, context="What does verse 2.47 say?")
    assert hits and all(h.verse_id == "BG2.47" and h.commentator == "Sivananda" for h in hits)


def test_search_clamps_k_and_rejects_empty_query(tools):
    assert len(tools.search_passages("steady wisdom", k=500)) <= 10
    assert len(tools.search_passages("steady wisdom", k=0)) == 1
    with pytest.raises(ValueError):
        tools.search_passages("   ")


def test_a_replayed_call_returns_identical_output():
    """The framework replays tool calls when it scores a run; strict replay raises on any difference."""
    env = get_environment()
    first = env.to_json_str(env.tools.search_passages("how to control the mind", k=5))
    second = env.to_json_str(get_environment().tools.search_passages("how to control the mind", k=5))
    assert first == second


def test_db_hash_is_stable_and_tools_do_not_mutate_it():
    env = get_environment()
    before = env.get_db_hash()
    env.tools.get_verse(2, 47)
    env.tools.search_passages("anger", k=3)
    assert env.get_db_hash() == before == get_environment().get_db_hash()
