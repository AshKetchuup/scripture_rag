import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest

import retrieval as r


def test_single_alias_is_plain_string():
    assert r.parse_query_filters("What does Shankara say about 2.47?") == {
        "chapter": 2, "verse": 47, "commentator": "sankar"}


def test_two_commentators_list_in_first_mention_order():
    f = r.parse_query_filters("Compare Shankara and Ramanuja on 2.47")
    assert f["commentator"] == ["sankar", "raman"]
    f = r.parse_query_filters("Compare Ramanuja and Shankara on 2.47")
    assert f["commentator"] == ["raman", "sankar"]


def test_aliases_of_same_commentator_collapse():
    f = r.parse_query_filters("Shankara, also called Sankaracharya, on 2.47")
    assert f["commentator"] == "sankar"
    assert r.all_commentators("shankara sankaracharya sankar") == ["sankar"]


def test_abhinavagupta_vs_abhinav():
    assert r.all_commentators("abhinavagupta") == ["abhinav"]
    assert r.last_commentator("abhinavagupta") == "abhinav"
    assert r.parse_query_filters("abhinavagupta on 2.47")["commentator"] == "abhinav"
    assert r.all_commentators("abhinava gupta and abhinav") == ["abhinav"]


def test_no_commentator_no_key():
    assert "commentator" not in r.parse_query_filters("what is dharma?")
    assert r.all_commentators("what is dharma?") == []


def test_last_commentator_unchanged_primary():
    assert r.last_commentator("shankara versus ramanuja") == "raman"


def test_word_boundary_preserved():
    assert r.all_commentators("unsivaness") == []


def test_to_chroma_where():
    assert r.to_chroma_where({}) is None
    assert r.to_chroma_where({"commentator": "sankar"}) == {"commentator": {"$eq": "sankar"}}
    assert r.to_chroma_where({"commentator": ["sankar", "raman"]}) == {
        "commentator": {"$in": ["sankar", "raman"]}}
    assert r.to_chroma_where({"chapter": 2, "verse": 47, "commentator": ["sankar", "raman"]}) == {
        "$and": [{"chapter": {"$eq": 2}}, {"verse": {"$eq": 47}},
                 {"commentator": {"$in": ["sankar", "raman"]}}]}


def _apply_where(meta, where):
    """Tiny interpreter for the where-dicts to_chroma_where emits."""
    if where is None:
        return True
    if "$and" in where:
        return all(_apply_where(meta, c) for c in where["$and"])
    ((field, cond),) = where.items()
    if "$eq" in cond:
        return meta.get(field) == cond["$eq"]
    return meta.get(field) in cond["$in"]


@pytest.mark.parametrize("filters", [
    {"commentator": "sankar"},
    {"commentator": ["sankar", "raman"]},
    {"chapter": 2, "verse": 47, "commentator": ["sankar", "raman"]},
    {"chapter": 2, "verse": 47},
    {},
])
def test_matches_filters_agrees_with_where(filters):
    where = r.to_chroma_where(filters)
    for commentator in ["sankar", "raman", "siva"]:
        for verse in (47, 48):
            meta = {"chapter": 2, "verse": verse, "commentator": commentator}
            assert r.matches_filters(meta, filters) == _apply_where(meta, where)


def test_resolve_filters_live_multi_suppresses_inheritance():
    f = r.resolve_filters("Compare Shankara and Ramanuja on that verse",
                          context="What does Sivananda say about 2.47?")
    assert f["commentator"] == ["sankar", "raman"]


def test_resolve_filters_single_followup_inherits():
    f = r.resolve_filters("what about 18.66?", context="What does Shankara say about 2.47?")
    assert f["commentator"] == "sankar"
    assert (f["chapter"], f["verse"]) == (18, 66)


def test_resolve_filters_single_live_beats_inherited_multi():
    f = r.resolve_filters("what about Sivananda on 18.66?",
                          context="Compare Shankara and Ramanuja on 2.47")
    assert f["commentator"] == "siva"
