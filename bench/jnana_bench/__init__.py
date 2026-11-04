"""Jnana evaluated the way tau-bench evaluates agents.

A tau2-bench plug-in: it adds a `jnana` domain, a `jnana_pipeline` agent and a task set to
tau2's registry without touching the tau2 source. Call `register_all()` once per process.

This is tau-bench-STYLE evaluation of a RAG chatbot (simulated users, policy rules, pass^k).
It is not an official tau-bench result and must never be reported as one.
"""

from __future__ import annotations

import os
from pathlib import Path

BENCH_DIR = Path(__file__).resolve().parents[1]

# The tau2-bench commit this was written and tested against. requirements.txt pins the same one
# (a test keeps them equal). Results from two different commits are not comparable.
TAU2_COMMIT = "6fe66e9b10bec6c582841e1961bf835287a6ac28"

# tau2 warns on import when its data dir is missing. The jnana domain keeps its data inside
# this package, so point tau2 at an empty directory of ours instead of its own checkout.
_data = BENCH_DIR / "tau2_data"
_data.mkdir(exist_ok=True)
os.environ.setdefault("TAU2_DATA_DIR", str(_data))

_registered = False


def register_all() -> None:
    """Idempotent: add the jnana domain, tasks and agent to tau2's registry."""
    global _registered
    if _registered:
        return
    from tau2.registry import registry

    from jnana_bench.agents import create_pipeline_agent
    from jnana_bench.domain.environment import get_environment, get_tasks, get_tasks_split

    registry.register_domain(get_environment, "jnana")
    registry.register_tasks(get_tasks, "jnana", get_task_splits=get_tasks_split)
    registry.register_agent_factory(create_pipeline_agent, "jnana_pipeline")
    _registered = True
