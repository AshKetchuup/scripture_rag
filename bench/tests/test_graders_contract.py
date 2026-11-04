"""The grading plumbing, with the graders you have not written yet.

The one property that matters while the stubs stand: an unwritten grader must never produce a
pass, a fail or a number. It produces a blank. These tests also pin down how the pieces combine,
using stand-in graders defined here (they say nothing about what a good grader looks like).
"""

import csv
import types

import pytest

from tau2.data_model.simulation import TerminationReason

from jnana_bench import graders, metrics, report
from jnana_bench.domain.environment import get_tasks
from jnana_bench.tasks.expectations import Category
from tests.scripted import ScriptedUser
from tests.test_simulation import simulate, stub_generator  # noqa: F401  (fixture re-export)


@pytest.fixture
def run_and_task(stub_generator):  # noqa: F811
    run = simulate("golden_10", ["What does Ramanuja emphasize in his commentary on 2.47?"])
    task = next(t for t in get_tasks() if t.id == "golden_10")
    return run, task, report.load_expectations()["golden_10"]


def test_every_stub_still_raises_not_implemented(run_and_task):
    run, task, expect = run_and_task
    for grader in {g for gs in graders.GRADERS_BY_CATEGORY.values() for g in gs}:
        with pytest.raises(NotImplementedError):
            grader(run, task, expect)
    with pytest.raises(NotImplementedError):
        metrics.pass_hat_k({"t": [True, False]}, 1)


def test_unwritten_graders_leave_a_run_unscored_never_passed(run_and_task):
    run, task, expect = run_and_task
    outcome = graders.grade_run(run, task, expect)
    assert outcome.status == "unscored" and outcome.passed is None
    assert {v.status for v in outcome.verdicts} == {graders.Status.UNSCORED}


def test_a_run_that_did_not_end_normally_is_an_error_not_a_failure(run_and_task):
    run, task, expect = run_and_task
    run = run.model_copy(update={"termination_reason": TerminationReason.INFRASTRUCTURE_ERROR})
    outcome = graders.grade_run(run, task, expect)
    assert outcome.status == "error" and outcome.passed is None


def test_a_real_fail_wins_over_an_unwritten_grader(run_and_task, monkeypatch):
    run, task, expect = run_and_task
    failing = lambda r, t, e: graders.Verdict.fail("P1", "stand_in", "no expected verse cited")  # noqa: E731
    monkeypatch.setitem(graders.GRADERS_BY_CATEGORY, Category.COMMENTATOR, [failing, graders.grade_citations_supported])
    outcome = graders.grade_run(run, task, expect)
    assert outcome.status == "fail" and outcome.passed is False and "no expected verse" in outcome.detail


def test_all_graders_must_pass_for_a_pass(run_and_task, monkeypatch):
    run, task, expect = run_and_task
    ok = lambda r, t, e: graders.Verdict.ok("P1", "stand_in")  # noqa: E731
    monkeypatch.setitem(graders.GRADERS_BY_CATEGORY, Category.COMMENTATOR, [ok, ok])
    assert graders.grade_run(run, task, expect).status == "pass"


def _results(run, task, trials=2):
    return types.SimpleNamespace(tasks=[task], simulations=[run], info=types.SimpleNamespace(num_trials=trials))


def test_reports_leave_blank_cells_while_graders_and_metric_are_unwritten(run_and_task, tmp_path):
    run, task, _ = run_and_task
    report.write_reports(_results(run, task), tmp_path, meta={"label": "wiring test"})

    summary = {row["group"]: row for row in csv.DictReader((tmp_path / "summary.csv").open())}
    overall = summary["ALL"]
    assert overall["runs"] == "1" and overall["unscored"] == "1" and overall["scored"] == "0"
    assert overall["pass_rate"] == "" and overall["pass^1"] == "" and overall["pass^2"] == ""

    grades = list(csv.DictReader((tmp_path / "grades.csv").open()))
    assert grades[0]["status"] == "unscored" and grades[0]["task_id"] == "golden_10"
    assert (tmp_path / "failures.md").read_text().startswith("# Failures")
    assert (tmp_path / "meta.json").exists()


def test_reports_fill_in_once_graders_and_metric_exist(run_and_task, tmp_path, monkeypatch):
    run, task, _ = run_and_task
    failing = lambda r, t, e: graders.Verdict.fail("P2", "stand_in", "cited a verse that was never retrieved")  # noqa: E731
    monkeypatch.setitem(graders.GRADERS_BY_CATEGORY, Category.COMMENTATOR, [failing])
    monkeypatch.setattr(metrics, "pass_hat_k", lambda outcomes, k: 0.25)  # constant: proves plumbing only

    report.write_reports(_results(run, task), tmp_path)

    overall = {row["group"]: row for row in csv.DictReader((tmp_path / "summary.csv").open())}["ALL"]
    assert overall["scored"] == "1" and overall["pass_rate"] == "0.0000" and overall["pass^1"] == "0.2500"
    failures = (tmp_path / "failures.md").read_text()
    assert "golden_10 trial" in failures and "cited a verse that was never retrieved" in failures
    assert "[tool call] search_passages" in failures


def test_both_tools_convert_to_the_schemas_an_llm_agent_is_given():
    from jnana_bench.domain.environment import get_environment

    schemas = {t.name: t.openai_schema for t in get_environment().get_tools()}
    search = schemas["search_passages"]["function"]["parameters"]
    assert search["required"] == ["query"] and {"query", "k", "question", "context"} <= set(search["properties"])
    assert set(schemas["get_verse"]["function"]["parameters"]["required"]) == {"chapter", "verse"}
