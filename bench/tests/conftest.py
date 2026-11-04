"""Offline test setup: no API keys, no network, no model download.

The retrieval index is built once per session with the `hashing` embedder (crude and
lexical) into a temp directory, so tests never touch data/processed/chroma. What these
tests can establish is wiring and behaviour that does not depend on embedding quality
(filters, tool contracts, trajectory extraction, report plumbing). They say nothing about
how good Jnana's answers are.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ["LOCAL_EMBED_BACKEND"] = "hashing"
os.environ.setdefault("LLM_PROVIDER", "gemini")
BENCH = Path(__file__).resolve().parents[1]
if str(BENCH) not in sys.path:
    sys.path.insert(0, str(BENCH))

import pytest  # noqa: E402

import jnana_bench  # noqa: E402
from jnana_bench import corpus  # noqa: E402

# A .env on the developer's machine can override the env var above (dotenv override=True).
corpus.rag.LOCAL_EMBED_BACKEND = "hashing"
corpus.rag.EMBEDDING_PROVIDER = "local"


@pytest.fixture(scope="session", autouse=True)
def hashing_index(tmp_path_factory):
    corpus.reset_caches()
    corpus.rag.CHROMA_PERSIST_DIR = tmp_path_factory.mktemp("chroma")
    # retrieval.py caches its BM25 index against the collection; start clean.
    corpus.retrieval._bm25_index = None
    corpus.retrieval._bm25_documents = None
    corpus.retrieval._bm25_signature = None
    corpus.collection()
    yield
    corpus.reset_caches()


@pytest.fixture(scope="session", autouse=True)
def tau2_language_pack():
    from jnana_bench import tau2_data

    try:
        tau2_data.ensure()
    except RuntimeError as error:  # offline machine: the pure-Python tests can still run
        pytest.skip(f"tau2 data unavailable ({error}); run: python -m jnana_bench.tau2_data", allow_module_level=False)


@pytest.fixture(scope="session", autouse=True)
def registered():
    jnana_bench.register_all()
    from tau2.registry import registry

    from tests.scripted import ScriptedUser

    registry.register_user(ScriptedUser, "scripted_user")


@pytest.fixture(autouse=True)
def clean_judge(monkeypatch, tmp_path):
    """Every test starts with no judge, an empty cache and no model names in the environment."""
    from jnana_bench import judge

    for name in ("BENCH_JUDGE_MODEL", "BENCH_AGENT_MODEL", "BENCH_ALLOW_SELF_JUDGE", "LLM_MODEL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("BENCH_JUDGE_CACHE", str(tmp_path / "judge_cache.jsonl"))
    judge.set_client(None)
    judge.reset_cache()
    yield
    judge.set_client(None)
    judge.reset_cache()
