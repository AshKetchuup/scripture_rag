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
    assert len(tasks) == len({t.id for t in tasks}) >= 50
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


def test_provisional_labels_are_flagged_for_review():
    provisional = [e.task_id for e in load_expectations().values() if e.label_status == "provisional"]
    assert provisional and not any(t.startswith("golden_") for t in provisional)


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
