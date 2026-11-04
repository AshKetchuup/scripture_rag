"""What the offline probe found about the real retriever, kept as tests.

The `xfail(strict=True)` tests state BEHAVIOUR WE WANT that the retriever does not have today. They are expected
to fail. If someone fixes the retriever, the test starts passing and strict mode turns that into a failure, with
the reason below, so the marker gets removed instead of the fix going unnoticed. The plain tests pin down what
already works. Filters do not depend on the embedder, so these hold with the offline `hashing` backend.
"""

import pytest

from jnana_bench import corpus, probe
from jnana_bench.trajectory import is_thin_passage


def retrieved(task_id, turn=-1):
    return probe.retrieve_turns(probe.TURNS[task_id])[turn]


def test_the_probe_covers_comparison_follow_up_and_thin_source_tasks_and_every_turn_returns_something():
    assert len(probe.TURNS) == 12
    for task_id in probe.TURNS:
        assert all(turn for turn in probe.retrieve_turns(probe.TURNS[task_id])), task_id


@pytest.mark.xfail(strict=True, reason="parse_query_filters returns ONE commentator, so a two-commentator question loses the "
                   "first-named side (docs/GRAPH_RETRIEVAL.md). Remove this marker when comparison retrieval is fixed.")
@pytest.mark.parametrize("task_id,names", [("cmp_01", ("sankar", "raman")), ("cmp_02", ("prabhu", "abhinav")),
                                           ("cmp_04", ("siva", "raman")), ("cmp_05", ("sankar", "prabhu"))])
def test_a_comparison_question_retrieves_both_commentators_it_names(task_id, names):
    keys = {key for _, key in retrieved(task_id)}
    assert set(names) <= keys


@pytest.mark.parametrize("task_id", ["cmp_01", "cmp_02", "cmp_04", "cmp_05"])
def test_today_a_comparison_question_retrieves_exactly_one_of_the_two_commentators(task_id):
    """Pins the current behaviour so the change is visible when it happens (the strict xfail above is the alarm)."""
    pairs = retrieved(task_id)
    assert len({key for _, key in pairs}) == 1 and len(pairs) == 1


@pytest.mark.parametrize("task_id,verse,key", [("fu_01", "BG2.47", "siva"), ("fu_04", "BG4.7", "prabhu"), ("fu_05", "BG18.66", "prabhu")])
def test_a_follow_up_with_a_referring_phrase_or_a_bare_name_keeps_the_verse_and_switches_commentator(task_id, verse, key):
    assert retrieved(task_id) == [(verse, key)]


@pytest.mark.xfail(strict=True, reason="'the next verse' is not treated as a reference back and never advances the verse number. "
                   "Remove this marker when follow-ups can step to the adjacent verse.")
def test_the_next_verse_resolves_to_the_adjacent_verse():
    assert "BG6.36" in {verse for verse, _ in retrieved("fu_02")}


def test_a_thin_source_question_hands_the_model_the_pointer_chunk_and_nothing_else():
    for task_id in ("ts_01", "ts_02", "ts_03"):
        (verse, key), = retrieved(task_id)
        assert is_thin_passage(corpus.passage_text(verse, key)), task_id


def test_the_probe_reports_only_the_retrieval_half_of_a_verdict():
    assert probe.retrieval_ok(probe.probe("cmp_01")) is False
    assert probe.retrieval_ok(probe.probe("fu_05")) is True, "a placeholder answer must not make a sound retrieval look like a failure"
    assert probe.retrieval_ok(probe.probe("ts_01")) is None
