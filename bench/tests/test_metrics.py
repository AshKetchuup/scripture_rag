"""The reliability metrics, checked three ways: hand-worked cases, brute-force enumeration (which does not use the
closed-form C(c,k)/C(n,k) the implementation uses), and properties that must hold for any input."""

import itertools
import random

import pytest

from jnana_bench import metrics


def brute_force_pass_hat(trials: list[bool], k: int) -> float:
    """Draw every k-subset of the trials; the fraction that is all passes."""
    subsets = list(itertools.combinations(range(len(trials)), k))
    return sum(all(trials[i] for i in subset) for subset in subsets) / len(subsets)


def brute_force_pass_at(trials: list[bool], k: int) -> float:
    subsets = list(itertools.combinations(range(len(trials)), k))
    return sum(any(trials[i] for i in subset) for subset in subsets) / len(subsets)


def test_hand_worked_cases():
    one = {"t": [True, True, False, False]}  # n=4, c=2
    assert [metrics.pass_hat_k(one, k) for k in (1, 2, 3, 4)] == pytest.approx([0.5, 1 / 6, 0.0, 0.0])
    assert [metrics.pass_at_k(one, k) for k in (1, 2, 3)] == pytest.approx([0.5, 5 / 6, 1.0])
    assert metrics.pass_hat_k({"a": [True] * 4, "b": [True] * 4}, 4) == 1.0
    assert metrics.pass_hat_k({"a": [False] * 4}, 1) == 0.0
    mixed = {"a": [True] * 4, "b": [False] * 4, "c": [True, True, False, False]}
    assert metrics.pass_hat_k(mixed, 2) == pytest.approx((1 + 0 + 1 / 6) / 3)


def test_pass_hat_1_is_the_plain_pass_rate_over_scored_runs():
    outcomes = {"a": [True, False, True], "b": [False, False, True]}
    assert metrics.pass_hat_k(outcomes, 1) == pytest.approx((2 / 3 + 1 / 3) / 2)


def test_it_is_not_the_with_replacement_estimate():
    # (c/n)**k would give 0.25 here; sampling without replacement from 4 trials with 2 passes gives 1/6.
    assert metrics.pass_hat_k({"t": [True, True, False, False]}, 2) != pytest.approx(0.25)


@pytest.mark.parametrize("seed", range(5))
def test_closed_form_agrees_with_enumeration_on_random_inputs(seed):
    rng = random.Random(seed)
    for _ in range(40):
        n = rng.randint(1, 8)
        trials = [rng.random() < rng.random() for _ in range(n)]
        for k in range(1, n + 1):
            assert metrics.pass_hat_k({"t": trials}, k) == pytest.approx(brute_force_pass_hat(trials, k))
            assert metrics.pass_at_k({"t": trials}, k) == pytest.approx(brute_force_pass_at(trials, k))


@pytest.mark.parametrize("seed", range(5))
def test_properties_that_hold_for_any_outcomes(seed):
    rng = random.Random(100 + seed)
    outcomes = {f"t{i}": [rng.random() < rng.random() for _ in range(5)] for i in range(25)}
    hats = [metrics.pass_hat_k(outcomes, k) for k in range(1, 6)]
    ats = [metrics.pass_at_k(outcomes, k) for k in range(1, 6)]
    assert all(0 <= v <= 1 for v in hats + ats)
    assert hats == sorted(hats, reverse=True), "asking for more consecutive successes cannot be easier"
    assert ats == sorted(ats), "more chances to succeed once cannot be harder"
    assert all(h <= a + 1e-12 for h, a in zip(hats, ats))
    assert hats[1 - 1] == pytest.approx(ats[1 - 1]), "with k=1 they are the same thing"
    assert metrics.reliability_gap(outcomes, 3) == pytest.approx(ats[2] - hats[2])


def test_a_task_with_too_few_scored_trials_is_dropped_and_reported_not_counted_as_failed():
    outcomes = {"full": [True] * 4, "short": [True, True]}
    estimate = metrics.pass_hat_k_estimate(outcomes, 3)
    assert (estimate.value, estimate.tasks_used, estimate.tasks_dropped) == (1.0, 1, 1)
    assert metrics.pass_hat_k_estimate(outcomes, 2).tasks_dropped == 0


def test_invalid_k_and_empty_inputs_raise_instead_of_returning_a_number():
    for bad in (0, -1, 2.5, True, None):
        with pytest.raises(ValueError):
            metrics.pass_hat_k({"t": [True]}, bad)
    with pytest.raises(ValueError, match="no task has 3 scored trials"):
        metrics.pass_hat_k({"t": [True]}, 3)
    with pytest.raises(ValueError):
        metrics.pass_hat_k({}, 1)


def test_interval_brackets_the_estimate_is_ordered_and_reproducible():
    outcomes = {f"t{i}": [i % 3 != 0] * 4 for i in range(30)}
    point = metrics.pass_hat_k(outcomes, 2)
    low, high = metrics.pass_hat_k_interval(outcomes, 2)
    assert low <= point <= high
    assert (low, high) == metrics.pass_hat_k_interval(outcomes, 2), "same seed, same interval"
    assert 0 <= low < high <= 1


def test_the_interval_narrows_as_tasks_are_added():
    def width(n_tasks):
        outcomes = {f"t{i}": [i % 3 != 0] * 4 for i in range(n_tasks)}
        low, high = metrics.pass_hat_k_interval(outcomes, 2)
        return high - low

    assert width(120) < width(12)


def test_an_all_pass_set_has_a_zero_width_interval():
    low, high = metrics.pass_hat_k_interval({f"t{i}": [True] * 3 for i in range(10)}, 3)
    assert (low, high) == (1.0, 1.0)


def test_paired_difference_pairs_by_task_and_names_who_moved():
    before = {"a": [False] * 4, "b": [True] * 4, "c": [True, False, True, False], "only_before": [True] * 4}
    after = {"a": [True] * 4, "b": [False] * 4, "c": [True, False, True, False], "only_after": [True] * 4}
    diff = metrics.paired_difference(before, after, 2)
    assert diff.tasks == 3, "only tasks present in both runs are compared"
    assert diff.improved == ["a"] and diff.regressed == ["b"]
    assert diff.delta == pytest.approx(0.0)


def test_a_clear_improvement_on_many_tasks_is_significant_and_a_noisy_one_is_not():
    before = {f"t{i}": [False] * 4 for i in range(40)}
    after = {f"t{i}": [True] * 4 for i in range(40)}
    assert metrics.paired_difference(before, after, 4).significant
    same = metrics.paired_difference(before, before, 4)
    assert same.delta == 0 and not same.significant and not same.improved and not same.regressed
    few_before = {f"t{i}": [False] * 4 for i in range(10)}
    few_after = {**few_before, "t0": [True] * 4}
    assert not metrics.paired_difference(few_before, few_after, 4).significant, "one task moving among ten proves nothing"


def test_consistency_labels():
    assert metrics.consistency({"a": [True] * 3, "b": [False] * 3, "c": [True, False, True], "d": []}) == {"a": "always", "b": "never", "c": "flaky"}
