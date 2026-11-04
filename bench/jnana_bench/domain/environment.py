"""Environment, task loading and splits for the `jnana` domain."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from tau2.data_model.tasks import Task
from tau2.environment.environment import Environment
from tau2.utils import load_file

from jnana_bench import corpus
from jnana_bench.domain.data_model import JnanaDB
from jnana_bench.domain.tools import JnanaTools

DOMAIN_DIR = Path(__file__).resolve().parent
POLICY_PATH = DOMAIN_DIR / "policy.md"
TASKS_PATH = DOMAIN_DIR.parent / "tasks" / "tasks.json"
SPLITS_PATH = DOMAIN_DIR.parent / "tasks" / "split_tasks.json"


def fingerprint() -> JnanaDB:
    """Cheap description of the corpus; it does not open the vector index."""
    return JnanaDB(
        corpus="bhagavad-gita",
        chunk_count=len(corpus.documents()),
        verse_count=len(corpus.by_verse()),
        commentators=sorted(corpus.rag.COMMENTATOR_KEYS),
        embedding_backend=corpus.rag.LOCAL_EMBED_BACKEND,
    )


def get_environment(db: Optional[JnanaDB] = None, solo_mode: bool = False) -> Environment:
    if solo_mode:
        raise ValueError("The jnana domain has no solo mode: there is no user-side action to take over.")
    db = db or fingerprint()
    return Environment(
        domain_name="jnana",
        policy=POLICY_PATH.read_text(encoding="utf-8"),
        tools=JnanaTools(db),
    )


def get_tasks(task_split_name: Optional[str] = None) -> list[Task]:
    tasks = [Task.model_validate(item) for item in load_file(TASKS_PATH)]
    if task_split_name is None:
        return tasks
    splits = get_tasks_split()
    if task_split_name not in splits:
        raise ValueError(f"Unknown split '{task_split_name}'. Available: {sorted(splits)}")
    wanted = set(splits[task_split_name])
    return [task for task in tasks if task.id in wanted]


def get_tasks_split() -> dict[str, list[str]]:
    return load_file(SPLITS_PATH)
