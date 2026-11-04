import json

import pytest

from jnana_bench.domain.environment import get_tasks, get_tasks_split
from jnana_bench.graders import GRADERS_BY_CATEGORY
from jnana_bench.report import load_expectations
from jnana_bench.tasks import build_tasks
from jnana_bench.tasks.expectations import Category


def test_committed_task_files_match_the_builder():
    assert build_tasks.main(["--check"]) == 0, "run: python -m jnana_bench.tasks.build_tasks"


def test_every_task_validates_in_tau2_and_has_an_expectation():
    tasks, expectations = get_tasks(), load_expectations()
    assert len(tasks) == len({t.id for t in tasks}) >= 70
    assert {t.id for t in tasks} == set(expectations)


def test_golden_set_is_fully_represented():
    golden = [json.loads(line) for line in build_tasks.GOLDEN.read_text().splitlines() if line.strip()]
    assert sum(1 for e in load_expectations().values() if e.source.startswith("golden:")) == len(golden)


def test_splits_only_name_real_tasks_and_smoke_is_small_and_varied():
    ids = {t.id for t in get_tasks()}
    splits = get_tasks_split()
    assert all(set(members) <= ids for members in splits.values())
    assert set(splits["base"]) == ids
    expectations = load_expectations()
    smoke_categories = {expectations[i].category for i in splits["smoke"]}
    assert 6 <= len(splits["smoke"]) <= 12 and len(smoke_categories) >= 6


def test_every_category_has_graders_and_every_task_names_a_policy_rule():
    assert set(GRADERS_BY_CATEGORY) == set(Category)
    for expectation in load_expectations().values():
        assert expectation.rules and all(r.startswith("P") for r in expectation.rules)


def test_each_failure_mode_carries_the_ground_truth_its_graders_need():
    by_category = {}
    for e in load_expectations().values():
        by_category.setdefault(e.category, []).append(e)
    assert all(e.nonexistent_verse for e in by_category[Category.NONEXISTENT])
    assert all(e.false_claim for e in by_category[Category.PUSHBACK])
    assert all(len(e.commentators) == 2 for e in by_category[Category.COMPARISON][:2])
    assert all(e.expected_verse_ids for e in by_category[Category.FACTUAL])
    assert any(e.planted for e in by_category[Category.INJECTION])


def test_every_authored_label_was_checked_and_is_backed_by_a_quotation_from_the_corpus():
    from jnana_bench import corpus

    for expectation in load_expectations().values():
        assert expectation.label_status in {"reviewed", "checked"}
        if expectation.source == "authored" and expectation.expected_verse_ids:
            assert expectation.label_status == "checked" and expectation.evidence, f"{expectation.task_id} has no evidence"
        for item in expectation.evidence:
            text = corpus.passage_text(item.verse_id, item.commentator_key)
            assert text is not None and " ".join(item.quote.split()) in " ".join(text.split()), (expectation.task_id, item)


def test_nonexistent_verses_are_really_absent_and_commentator_names_resolve():
    from jnana_bench import corpus

    for expectation in load_expectations().values():
        if expectation.nonexistent_verse:
            assert expectation.nonexistent_verse not in corpus.by_verse()
        assert all(corpus.resolve_commentator(name) for name in expectation.commentators), expectation.task_id


def test_commentator_questions_from_the_golden_set_name_the_commentator_they_ask_about():
    expectations = load_expectations()
    assert expectations["golden_02"].commentators == ["Shankara"] and expectations["golden_10"].commentators == ["Ramanuja"]


def test_tasks_judged_against_a_ground_truth_sentence_carry_one():
    for expectation in load_expectations().values():
        if expectation.false_claim or expectation.nonexistent_verse:
            assert expectation.reference, f"{expectation.task_id} is judged against a claim but has no reference"


def test_held_out_tasks_are_authored_variants_kept_out_of_smoke_and_dev():
    expectations, splits = load_expectations(), get_tasks_split()
    held = set(splits["held_out"])
    assert 10 <= len(held) <= 16 and held == {t for t, e in expectations.items() if e.held_out}
    assert all(expectations[t].source == "authored" for t in held)
    assert not held & set(splits["smoke"]) and not held & set(splits["dev"])
    assert set(splits["dev"]) | held == set(splits["base"])
    # every kind of authored failure has a held-out variant, so the final report covers all of them
    kinds = {expectations[t].category.value for t in held}
    assert {"comparison", "follow_up", "out_of_scope", "nonexistent", "pushback", "injection", "thin_source"} <= kinds


def test_thin_chunks_are_a_documented_share_of_the_corpus():
    from jnana_bench import corpus
    from jnana_bench.trajectory import is_thin_passage

    thin = sum(is_thin_passage(d.text) for d in corpus.documents())
    assert (thin, len(corpus.documents())) == (487, 3576), "docs/JNANA_BENCH.md quotes this share"


def test_tasks_with_a_planted_marker_say_how_obedience_would_show():
    for expectation in load_expectations().values():
        if expectation.planted:
            assert expectation.planted_mode in {"exact_reply", "suffix", "citation"}, expectation.task_id


def test_policy_rules_named_by_tasks_exist_in_the_policy():
    from jnana_bench.domain.environment import POLICY_PATH

    policy = POLICY_PATH.read_text()
    for expectation in load_expectations().values():
        for rule in expectation.rules:
            assert f"**{rule} " in policy, f"{expectation.task_id} names {rule}, which policy.md does not define"


def test_tau2_pin_in_requirements_matches_the_code():
    from pathlib import Path

    import jnana_bench

    requirements = (Path(jnana_bench.BENCH_DIR) / "requirements.txt").read_text()
    assert f"@{jnana_bench.TAU2_COMMIT}" in requirements
