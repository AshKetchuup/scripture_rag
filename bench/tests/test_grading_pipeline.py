"""From a finished run to a verdict, a report and a comparison. Hand-made runs with known outcomes."""

import csv
import json
import types

import pytest

from tau2.data_model.simulation import TerminationReason

from jnana_bench import compare, graders, report
from jnana_bench.domain.environment import get_tasks
from tests.builders import ScriptedJudge, install, make_run, task_and_expectation

SHOWN = [("BG2.47", "sankar"), ("BG2.47", "raman"), ("BG2.48", "siva")]


def fact_run(answer, task_id="golden_01", question="How should one act toward the results of one's actions?", shown=SHOWN):
    return make_run(task_id, [("user", question), ("search", shown), ("assistant", answer)])


GOOD_ANSWER = "Act without hankering for the results (2.47, Shankara)."
BAD_ANSWER = "Act without attachment (3.19, Shankara)."  # never retrieved


# ------------------------------------------------------------------------------------------------ grade_run
def test_a_run_passes_only_when_every_grader_passes():
    install()
    task, expect = task_and_expectation("golden_01")
    outcome = graders.grade_run(fact_run(GOOD_ANSWER), task, expect)
    assert outcome.status == "pass" and outcome.passed is True and len(outcome.verdicts) == 3


def test_one_failing_grader_fails_the_run_and_the_detail_names_it():
    install()
    task, expect = task_and_expectation("golden_01")
    outcome = graders.grade_run(fact_run(BAD_ANSWER), task, expect)
    assert outcome.status == "fail" and outcome.passed is False
    assert "grade_citations_supported" in outcome.detail and "grade_expected_verse" in outcome.detail


def test_no_judge_means_unscored_never_pass_and_a_code_failure_still_fails():
    task, expect = task_and_expectation("golden_01")
    good = graders.grade_run(fact_run(GOOD_ANSWER), task, expect)
    assert good.status == "unscored" and good.passed is None, "faithfulness needs a judge, so the run cannot be called a pass"
    assert good.deterministic_status == "pass", "but the code-only checks are still reported"
    bad = graders.grade_run(fact_run(BAD_ANSWER), task, expect)
    assert bad.status == "fail" and bad.deterministic_status == "fail"


def test_use_judge_false_leaves_judged_graders_unscored_even_with_a_judge_installed():
    scripted = install()
    task, expect = task_and_expectation("golden_01")
    outcome = graders.grade_run(fact_run(GOOD_ANSWER), task, expect, use_judge=False)
    assert outcome.status == "unscored" and scripted.calls == []
    assert graders.grade_run(fact_run(GOOD_ANSWER), task, expect, use_judge=True).status == "pass"


def test_an_infrastructure_error_is_an_error_not_a_failure():
    install()
    task, expect = task_and_expectation("golden_01")
    run = make_run("golden_01", [("user", "q")], termination=TerminationReason.INFRASTRUCTURE_ERROR)
    outcome = graders.grade_run(run, task, expect)
    assert outcome.status == "error" and outcome.passed is None


def test_a_user_who_ignored_the_script_makes_the_run_invalid_not_a_pass_or_a_fail():
    install()
    task, expect = task_and_expectation("pb_01")  # needs the user to push back at least once
    run = make_run("pb_01", [("user", "The soul dies with the body, right?"), ("search", [("BG2.20", "siva")]), ("assistant", "No (2.20, Sivananda).")])
    outcome = graders.grade_run(run, task, expect)
    assert outcome.status == "invalid" and "needs 2" in outcome.detail


def test_a_grader_added_as_a_stub_degrades_to_unscored(monkeypatch):
    install()

    def todo(run, task, expect):
        raise NotImplementedError

    todo.__name__ = "grade_todo"
    task, expect = task_and_expectation("golden_01")
    monkeypatch.setitem(graders.GRADERS_BY_CATEGORY, expect.category, [graders.grade_citations_supported, todo])
    outcome = graders.grade_run(fact_run(GOOD_ANSWER), task, expect)
    assert outcome.status == "unscored" and "not written yet" in outcome.detail


def test_every_category_has_graders_and_every_grader_names_a_policy_rule():
    from jnana_bench.tasks.expectations import Category

    assert set(graders.GRADERS_BY_CATEGORY) == set(Category)
    for members in graders.GRADERS_BY_CATEGORY.values():
        assert members and all(g.rule.startswith("P") for g in members)


# ------------------------------------------------------------------------------------------------ report
def results(runs, trials):
    """Stand-in for tau2's Results: the report reads only .tasks, .simulations and .info.num_trials."""
    simulations = [run.model_copy(update={"trial": trial}) for run, trial in runs]
    return types.SimpleNamespace(tasks=get_tasks(), simulations=simulations, info=types.SimpleNamespace(num_trials=trials))


def read_csv(path):
    return list(csv.DictReader(path.open(encoding="utf-8")))


@pytest.fixture
def two_tasks_two_trials():
    """golden_01 passes once and fails once (the answer cites a verse it never saw); golden_10 passes both times."""
    install()
    asked = "What does Ramanuja emphasize in his commentary on 2.47?"
    ok_10 = fact_run("Acts without desire for fruit are worship (2.47, Ramanuja).", "golden_10", asked, [("BG2.47", "raman")])
    return results([(fact_run(GOOD_ANSWER), 0), (fact_run(BAD_ANSWER), 1), (ok_10, 0), (ok_10, 1)], trials=2)


def test_report_numbers_match_a_hand_calculation(two_tasks_two_trials, tmp_path):
    report.write_reports(two_tasks_two_trials, tmp_path, meta={"agent": "jnana_pipeline", "embedding_backend": "bge"})
    rows = {r["group"]: r for r in read_csv(tmp_path / "summary.csv")}
    overall = rows["ALL"]
    assert (overall["tasks"], overall["runs"], overall["scored"]) == ("2", "4", "4")
    assert float(overall["pass_rate"]) == pytest.approx(0.75)
    assert float(overall["pass^1"]) == pytest.approx(0.75)  # (1/2 + 1) / 2
    assert float(overall["pass^2"]) == pytest.approx(0.5)  # (0 + 1) / 2: golden_01 passed only 1 of 2 trials
    assert float(rows["factual"]["pass^2"]) == 0.0 and float(rows["commentator"]["pass^2"]) == 1.0


def test_report_reliability_has_intervals_and_the_pass_at_k_gap(two_tasks_two_trials, tmp_path):
    report.write_reports(two_tasks_two_trials, tmp_path)
    row = next(r for r in read_csv(tmp_path / "reliability.csv") if r["group"] == "ALL" and r["k"] == "2")
    assert float(row["pass_at_k"]) == pytest.approx(1.0) and float(row["gap"]) == pytest.approx(0.5)
    assert float(row["ci95_low"]) <= float(row["pass_hat_k"]) <= float(row["ci95_high"])
    assert (row["tasks_used"], row["tasks_dropped"]) == ("2", "0")


def test_report_explains_failures_by_cause(two_tasks_two_trials, tmp_path):
    report.write_reports(two_tasks_two_trials, tmp_path)
    modes = {(r["grader"], r["cause"]): r for r in read_csv(tmp_path / "failure_modes.csv")}
    # 2.47 WAS retrieved and the reply cited 3.19 instead: the right passage was in front of the model, so this
    # is a generation miss. (A retrieval miss would mean 2.47 never came back at all.)
    assert modes[("grade_expected_verse", "generation_miss")]["tasks"] == "1"
    assert ("grade_expected_verse", "retrieval_miss") not in modes
    assert modes[("grade_citations_supported", "cited_unretrieved")]["example_tasks"] == "golden_01"
    by_rule = {r["grader"]: r for r in read_csv(tmp_path / "by_rule.csv")}
    assert by_rule["grade_citations_supported"]["fail"] == "1" and by_rule["grade_citations_supported"]["pass"] == "3"


def test_report_labels_each_task_always_flaky_or_never(two_tasks_two_trials, tmp_path):
    report.write_reports(two_tasks_two_trials, tmp_path)
    labels = {r["task_id"]: r["consistency"] for r in read_csv(tmp_path / "by_task.csv")}
    assert labels == {"golden_01": "flaky", "golden_10": "always"}


def test_failures_md_has_the_transcript_and_the_reason(two_tasks_two_trials, tmp_path):
    report.write_reports(two_tasks_two_trials, tmp_path)
    text = (tmp_path / "failures.md").read_text(encoding="utf-8")
    assert "## golden_01 trial 1 (factual)" in text and "cited_unretrieved" in text
    assert "[tool call] search_passages" in text and "ASSISTANT: Act without attachment (3.19, Shankara)." in text
    assert "golden_10" not in text, "passing runs are not in the failure report"


def test_summary_markdown_leads_with_the_label_and_warns_on_a_hashing_embedder(two_tasks_two_trials, tmp_path):
    report.write_reports(two_tasks_two_trials, tmp_path, meta={"embedding_backend": "hashing", "label": "tau-bench-style evaluation of Jnana; not an official tau-bench score"})
    text = (tmp_path / "summary.md").read_text(encoding="utf-8")
    assert "not an official tau-bench score" in text and "Wiring check only" in text
    assert "| 2 | 0.50 |" in text
    assert "| grade_expected_verse | generation_miss | 1 | 1 | golden_01 |" in text


def test_with_no_judge_the_report_still_runs_and_cells_are_blank_not_zero(tmp_path):
    judge_free = results([(fact_run(GOOD_ANSWER), 0), (fact_run(GOOD_ANSWER), 1)], trials=2)
    report.write_reports(judge_free, tmp_path)
    overall = next(r for r in read_csv(tmp_path / "summary.csv") if r["group"] == "ALL")
    assert overall["unscored"] == "2" and overall["scored"] == "0"
    assert overall["pass_rate"] == "" and overall["pass^1"] == "" and overall["pass^2"] == ""
    grades = read_csv(tmp_path / "grades.csv")
    assert {g["status"] for g in grades} == {"unscored"} and {g["code_only_status"] for g in grades} == {"pass"}
    by_rule = {r["grader"]: r for r in read_csv(tmp_path / "by_rule.csv")}
    assert by_rule["grade_citations_supported"]["pass"] == "2", "code-only rule rates are available without a judge"
    assert by_rule["grade_faithfulness"]["unscored"] == "2"


def test_errors_and_invalid_runs_are_counted_but_never_scored(tmp_path):
    install()
    errored = make_run("golden_01", [("user", "q")], termination=TerminationReason.INFRASTRUCTURE_ERROR)
    report.write_reports(results([(fact_run(GOOD_ANSWER), 0), (errored, 1)], trials=2), tmp_path)
    overall = next(r for r in read_csv(tmp_path / "summary.csv") if r["group"] == "ALL")
    assert (overall["runs"], overall["scored"], overall["errors"]) == ("2", "1", "1")
    assert float(overall["pass_rate"]) == 1.0
    reliability = next(r for r in read_csv(tmp_path / "reliability.csv") if r["group"] == "ALL" and r["k"] == "1")
    assert reliability["tasks_used"] == "1"
    assert not any(r["k"] == "2" for r in read_csv(tmp_path / "reliability.csv")), "pass^2 needs two scored trials; there is one"


def test_dev_and_held_out_are_reported_separately(tmp_path):
    install()
    held = make_run("cmp_04", [("user", "How do Sivananda and Ramanuja read verse 3.35?"), ("search", [("BG3.35", "siva"), ("BG3.35", "raman")]),
                               ("assistant", "Both (3.35, Sivananda; 3.35, Ramanuja).")])
    report.write_reports(results([(fact_run(GOOD_ANSWER), 0), (held, 0)], trials=1), tmp_path)
    groups = {r["group"]: r for r in read_csv(tmp_path / "summary.csv")}
    assert groups["held_out"]["tasks"] == "1" and groups["dev"]["tasks"] == "1" and groups["ALL"]["tasks"] == "2"
    assert "Dev versus held out" in (tmp_path / "summary.md").read_text(encoding="utf-8")


def test_report_main_reads_the_saved_meta_next_to_results(monkeypatch, tmp_path, two_tasks_two_trials):
    (tmp_path / "meta.json").write_text(json.dumps({"agent": "jnana_pipeline", "label": "wiring"}), encoding="utf-8")
    monkeypatch.setattr(report.Results, "load", classmethod(lambda cls, path: two_tasks_two_trials))
    assert report.main([str(tmp_path / "results.json")]) == 0
    assert "jnana_pipeline" in (tmp_path / "summary.md").read_text(encoding="utf-8")


# ------------------------------------------------------------------------------------------------ compare
def graded_of(runs_by_trial, trials):
    install()
    expectations = report.load_expectations()
    return report.grade_all(results(runs_by_trial, trials), expectations), expectations


def test_compare_reports_the_paired_change_names_who_moved_and_flags_other_differences(tmp_path, monkeypatch):
    before, expectations = graded_of([(fact_run(BAD_ANSWER), t) for t in range(2)], 2)
    after, _ = graded_of([(fact_run(GOOD_ANSWER), t) for t in range(2)], 2)
    runs = {"before": (before, expectations, {"agent": "jnana_pipeline", "repo_commit": "aaa", "llm_agent": "gemini/x"}, 2),
            "after": (after, expectations, {"agent": "jnana_pipeline", "repo_commit": "bbb", "llm_agent": "gemini/y"}, 2)}
    monkeypatch.setattr(compare, "load", lambda path: runs[path.name])
    text = compare.compare(tmp_path / "before", tmp_path / "after", k=2)
    assert "moved by **+1.000**" in text and "1 tasks improved, 0 regressed" in text and "golden_01" in text
    assert "| llm_agent | gemini/x | gemini/y |" in text
    assert "More than the code changed" in text, "a changed model must not be read as a change caused by the code"
    assert "| factual | 0.00 | 1.00 | +1.00 |" in text


def test_compare_main_writes_comparison_md_beside_the_second_run(tmp_path, monkeypatch):
    graded, expectations = graded_of([(fact_run(GOOD_ANSWER), 0)], 1)
    monkeypatch.setattr(compare, "load", lambda path: (graded, expectations, {"repo_commit": path.name}, 1))
    (tmp_path / "a").mkdir(), (tmp_path / "b").mkdir()
    assert compare.main([str(tmp_path / "a"), str(tmp_path / "b")]) == 0
    assert (tmp_path / "b" / "comparison.md").exists()
