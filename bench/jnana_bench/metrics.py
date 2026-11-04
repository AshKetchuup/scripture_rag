"""Reliability metrics.

tau-bench's headline number is not "how often does the agent succeed" but "how often does it
succeed EVERY time". A support agent that resolves a request 8 times in 10 is not reliable,
and pass^k is the number that shows it. Alongside it this module computes pass@k (succeeds AT
LEAST ONCE in k tries): the distance between the two is how much of the agent's apparent
ability is luck, which is the point of running several trials.

Inputs are `outcomes: dict[task_id, list[bool]]`, one bool per SCORED trial. Runs that ended in an
infrastructure error, an invalid script, or an unscored verdict are not in the lists, so a task can
have fewer than n entries. See `usable` for what that does to k.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from math import comb

Outcomes = dict[str, list[bool]]


@dataclass(frozen=True)
class Estimate:
    value: float
    tasks_used: int  # tasks with at least k scored trials
    tasks_dropped: int  # tasks with fewer, left out of the mean


def _check_k(k: int) -> None:
    if not isinstance(k, int) or isinstance(k, bool) or k < 1:
        raise ValueError(f"k must be an integer >= 1, got {k!r}")


def usable(outcomes: Outcomes, k: int) -> dict[str, tuple[int, int]]:
    """{task: (n, c)} for tasks with at least k scored trials; n trials, c passes.

    A task with fewer than k scored trials cannot say whether the agent passes k in a row, so it is dropped
    from the mean rather than counted as a failure. Counting it as a failure would turn an API outage into
    a bad score for the agent. The cost is that the denominator changes, so every estimate reports how many
    tasks it used and how many it dropped."""
    _check_k(k)
    return {task: (len(trials), sum(map(bool, trials))) for task, trials in outcomes.items() if len(trials) >= k}


def _per_task_pass_hat(n: int, c: int, k: int) -> float:
    # The chance that k trials drawn without replacement from the n are all passes: C(c,k) / C(n,k).
    # (c/n)**k would be the chance with replacement, which overstates reliability on small n.
    return comb(c, k) / comb(n, k)


def _per_task_pass_at(n: int, c: int, k: int) -> float:
    # The chance that k trials drawn without replacement include at least one pass.
    return 1.0 - comb(n - c, k) / comb(n, k)


def _estimate(outcomes: Outcomes, k: int, per_task) -> Estimate:
    rows = usable(outcomes, k)
    if not rows:
        raise ValueError(f"no task has {k} scored trials, so pass^{k} cannot be computed")
    value = sum(per_task(n, c, k) for n, c in rows.values()) / len(rows)
    return Estimate(value, len(rows), len(outcomes) - len(rows))


def pass_hat_k_estimate(outcomes: Outcomes, k: int) -> Estimate:
    """pass^k with the number of tasks it rests on."""
    return _estimate(outcomes, k, _per_task_pass_hat)


def pass_at_k_estimate(outcomes: Outcomes, k: int) -> Estimate:
    return _estimate(outcomes, k, _per_task_pass_at)


def pass_hat_k(outcomes: Outcomes, k: int) -> float:
    """pass^k: the probability that the agent succeeds on ALL of k independent trials of a task, averaged
    over tasks. For one task with n trials of which c passed it is C(c, k) / C(n, k). pass^1 is the plain
    pass rate. Tasks with fewer than k scored trials are left out (see `usable`).

    Worked by hand: n=4, c=2 gives pass^1 = 0.5, pass^2 = 1/6, pass^3 = 0. All trials pass gives 1.0 for
    every k <= n; none passing gives 0.0.
    """
    return pass_hat_k_estimate(outcomes, k).value


def pass_at_k(outcomes: Outcomes, k: int) -> float:
    """pass@k: the probability of at least one success in k trials, averaged over tasks."""
    return pass_at_k_estimate(outcomes, k).value


def reliability_gap(outcomes: Outcomes, k: int) -> float:
    """pass@k - pass^k, over the same tasks. 0 means the agent either always or never solves a task.
    A large gap means it can solve tasks it does not solve reliably."""
    rows = usable(outcomes, k)
    if not rows:
        raise ValueError(f"no task has {k} scored trials")
    return sum(_per_task_pass_at(n, c, k) - _per_task_pass_hat(n, c, k) for n, c in rows.values()) / len(rows)


# ---- uncertainty -----------------------------------------------------------------------------------------
def _percentile(sorted_values: list[float], q: float) -> float:
    position = q * (len(sorted_values) - 1)
    low, high = int(position), min(int(position) + 1, len(sorted_values) - 1)
    return sorted_values[low] + (sorted_values[high] - sorted_values[low]) * (position - low)


def bootstrap_interval(values: list[float], n_boot: int = 4000, seed: int = 0, alpha: float = 0.05) -> tuple[float, float]:
    """Percentile bootstrap interval for the mean of per-task values, resampling TASKS with replacement.

    Resampling tasks (not runs) is the right unit: the trials of one task are not independent evidence about
    the agent, but different tasks are. With a few dozen tasks the interval is wide, and it should be."""
    if not values:
        raise ValueError("no values to resample")
    rng = random.Random(seed)
    size = len(values)
    means = sorted(sum(values[rng.randrange(size)] for _ in range(size)) / size for _ in range(n_boot))
    return _percentile(means, alpha / 2), _percentile(means, 1 - alpha / 2)


def pass_hat_k_interval(outcomes: Outcomes, k: int, n_boot: int = 4000, seed: int = 0, alpha: float = 0.05) -> tuple[float, float]:
    rows = usable(outcomes, k)
    if not rows:
        raise ValueError(f"no task has {k} scored trials")
    return bootstrap_interval([_per_task_pass_hat(n, c, k) for n, c in rows.values()], n_boot, seed, alpha)


@dataclass(frozen=True)
class PairedDifference:
    delta: float  # b minus a, in pass^k
    low: float
    high: float
    tasks: int  # tasks both runs have at least k scored trials for
    improved: list[str]  # tasks whose per-task pass^k went up
    regressed: list[str]  # tasks whose went down

    @property
    def significant(self) -> bool:
        """The interval excludes zero. With a few dozen tasks, expect this to be rare for small changes."""
        return self.low > 0 or self.high < 0


def paired_difference(a: Outcomes, b: Outcomes, k: int, n_boot: int = 4000, seed: int = 0, alpha: float = 0.05) -> PairedDifference:
    """Change in pass^k from run `a` to run `b` on the tasks both have, with a bootstrap interval.

    Paired: each task is compared with itself, which removes the (large) variation in task difficulty that an
    unpaired comparison would drown in. This is the right test for a before/after on the same task set.
    """
    ra, rb = usable(a, k), usable(b, k)
    shared = sorted(set(ra) & set(rb))
    if not shared:
        raise ValueError(f"no task has {k} scored trials in both runs")
    diffs = [_per_task_pass_hat(*rb[t], k) - _per_task_pass_hat(*ra[t], k) for t in shared]
    low, high = bootstrap_interval(diffs, n_boot, seed, alpha)
    eps = 1e-12
    return PairedDifference(
        delta=sum(diffs) / len(diffs),
        low=low,
        high=high,
        tasks=len(shared),
        improved=[t for t, d in zip(shared, diffs) if d > eps],
        regressed=[t for t, d in zip(shared, diffs) if d < -eps],
    )


def consistency(outcomes: Outcomes) -> dict[str, str]:
    """'always' (every scored trial passed), 'never', or 'flaky'. Flaky tasks are the unreliability pass^k punishes."""
    out = {}
    for task, trials in outcomes.items():
        if not trials:
            continue
        out[task] = "always" if all(trials) else "never" if not any(trials) else "flaky"
    return out
