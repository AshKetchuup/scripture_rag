"""
pass^k, the reliability metric from Sierra's τ-bench. WRITE THIS BY HAND (AGENTS.md:
the owner writes the eval metrics). The docstring is the full spec; delete the
`raise NotImplementedError` once it is implemented. run.py leaves the pass^k columns
blank until then, and tests/test_tau_bench.py checks it against worked examples.
"""

from __future__ import annotations


def pass_hat_k(successes: int, trials: int, k: int) -> float:
    """Chance that k trials of ONE task, drawn from the n you ran, ALL succeed.

    You ran the same task `trials` (n) times and `successes` (c) of them passed. If you
    picked k of those n runs at random without replacement, what is the probability that
    every one of the k is a pass?

        pass^k = C(c, k) / C(n, k)          (C = "n choose k", math.comb)

    The benchmark score is the mean of this over every task (done in run.py).

    Why not just average the n rewards? That is pass^1, the success rate. pass^k asks a
    harder question: would a user who asks the same thing k times get a good answer EVERY
    time? An agent that is right 75% of the time at random has pass^1 = 0.75 but
    pass^4 = 0.32. One that always gets the same 3 tasks of 4 right has pass^1 = 0.75 and
    pass^4 = 0.75. Same accuracy, very different reliability.

    Contrast pass@k (code-generation benchmarks): the chance that AT LEAST ONE of k
    passes. pass@k rises with k; pass^k falls with k.

    Edge cases the tests pin down:
    - k > n is a usage error: raise ValueError (you cannot draw 4 runs out of 3).
    - c < k gives 0.0 (math.comb returns 0, which is the right answer).
    - k == 0 is 1.0 by convention (C(c, 0) / C(n, 0) = 1 / 1).
    - pass_hat_k(c, n, 1) == c / n.

    Worked examples: pass_hat_k(4, 4, 4) == 1.0, pass_hat_k(3, 4, 2) == 0.5,
    pass_hat_k(2, 4, 3) == 0.0.
    """
    raise NotImplementedError("pass_hat_k: see the docstring for the spec")
