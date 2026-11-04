"""Reliability metric. YOU WRITE THIS (it is the project's rule that metrics are yours).

tau-bench's headline number is not "how often does the agent succeed" but "how often does
it succeed EVERY time". A support agent that resolves a request 8 times in 10 is not
reliable, and pass^k is the number that shows it.
"""

from __future__ import annotations


def pass_hat_k(outcomes: dict[str, list[bool]], k: int) -> float:
    """pass^k: the probability that an agent succeeds on ALL of k independent trials of a task,
    averaged over tasks.

    Args:
        outcomes: task id -> one bool per trial (True = the run passed). Every task has
            the same number of trials n, and only scored runs are included, so a task may
            have fewer than n entries if some runs were errors or unscored. Decide, and write
            down, what to do about tasks with fewer than k scored trials (drop them? count
            them as failures?). Dropping silently changes the denominator.
        k: 1 <= k <= n.

    Returns:
        A float in [0, 1].

    The tau-bench definition for one task with n trials of which c passed is the chance that
    k trials drawn without replacement are all passes: C(c, k) / C(n, k). Convince yourself
    why that is not simply (c / n) ** k, and why pass^1 is the plain pass rate.
    Then average over tasks. `math.comb` is the only tool you need.

    Check yourself on cases you can do by hand: all trials pass -> 1.0; none -> 0.0; one task,
    n=4, c=2: pass^1 = 0.5, pass^2 = 1/6, pass^3 = 0.
    """
    raise NotImplementedError("write me: see the docstring")
