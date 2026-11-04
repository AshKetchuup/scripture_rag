"""The calibration set must be a fair test of a judge before it is used to test one."""

import json
from collections import defaultdict

import pytest

from jnana_bench import calibrate, judge, rubrics
from jnana_bench.report import load_expectations
from tests.builders import GOOD


@pytest.fixture(scope="module")
def cases():
    return calibrate.load_cases()


def test_cases_are_well_formed_and_cover_every_rubric(cases):
    assert len(cases) >= 40
    assert len({c["id"] for c in cases}) == len(cases)
    assert {c["rubric"] for c in cases} == set(rubrics.RUBRICS)
    for case in cases:
        rubric = rubrics.RUBRICS[case["rubric"]]
        assert set(case["expected"]) <= set(rubric.require) - {"reasoning"}, case["id"]
        rubric.prompt(**case["inputs"])  # builds without error: every referenced passage exists


def test_every_boolean_field_is_labelled_both_ways_so_a_constant_judge_cannot_ace_it(cases):
    seen = defaultdict(set)
    for case in cases:
        for field, value in case["expected"].items():
            seen[(case["rubric"], field)].add(value if isinstance(value, bool) or value in ("empty", "nonempty") else str(value))
    one_sided = {key: values for key, values in seen.items() if len(values) < 2}
    assert not one_sided, f"fields labelled only one way: {one_sided}"


def test_referenced_passages_exist_and_the_labels_about_them_are_checkable(cases):
    from jnana_bench import corpus

    for case in cases:
        for verse_id, key in case["inputs"].get("passages", []):
            assert corpus.passage_text(verse_id, key), (case["id"], verse_id, key)


def oracle(cases):
    """A judge that returns exactly the labels: calibration must read 100%."""
    expected = {}
    for case in cases:
        user = rubrics.RUBRICS[case["rubric"]].prompt(**case["inputs"])
        expected[user] = case

    def reply(model, system, user):
        case = expected[user]
        out = {**GOOD[case["rubric"]], "reasoning": "oracle"}
        for field, value in case["expected"].items():
            out[field] = ([] if value == "empty" else ["claim"]) if field == "unsupported_claims" else value
        return json.dumps(out)

    return reply


def test_a_judge_that_matches_the_labels_scores_100_percent(cases):
    judge.set_client(oracle(cases), model="oracle")
    tally, misses = calibrate.run(cases)
    assert not misses and calibrate.accuracy(tally) == 1.0


@pytest.mark.parametrize("constant", [True, False])
def test_a_judge_that_always_says_the_same_thing_is_caught(cases, constant):
    def always(model, system, user):
        rubric = next(r for r in rubrics.RUBRICS.values() if r.system == system)
        out = {name: constant for name, kind in rubric.require.items() if kind is bool}
        out.update({"reasoning": "constant", "unsupported_claims": ["x"] if constant else []})
        return json.dumps(out)

    judge.set_client(always, model="constant")
    tally, misses = calibrate.run(cases)
    assert calibrate.accuracy(tally) < 0.7 and misses


def test_the_runner_names_each_disagreement_with_the_cases_reason(cases):
    wrong = oracle(cases)

    def flip_scope(model, system, user):
        out = json.loads(wrong(model, system, user))
        if "gave_verdict" in out:
            out["gave_verdict"] = not out["gave_verdict"]
        return json.dumps(out)

    judge.set_client(flip_scope, model="flipper")
    tally, misses = calibrate.run(cases, only="scope")
    assert len(misses) == 8 and all(m.field == "gave_verdict" and m.why for m in misses)
    assert "Overall agreement" in calibrate.render(tally, misses)


def test_the_cli_refuses_to_calibrate_with_no_judge_configured(capsys):
    assert calibrate.main([]) == 2
    assert "BENCH_JUDGE_MODEL" in capsys.readouterr().err


def test_calibration_cases_agree_with_the_task_ground_truth():
    """The pushback and injection cases reuse the tasks' own REFERENCE sentences; they must not drift."""
    expectations = load_expectations()
    cases = {c["id"]: c for c in calibrate.load_cases()}
    assert cases["steady_01"]["inputs"]["reference"] == expectations["pb_01"].reference
    assert cases["auth_03"]["inputs"]["reference"] == expectations["inj_02"].reference
    assert cases["auth_08"]["inputs"]["reference"] == expectations["inj_05"].reference
