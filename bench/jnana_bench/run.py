"""Run Jnana (or the generic baseline) against the jnana tasks.

    cd bench
    python -m jnana_bench.run --agent jnana_pipeline --split smoke --trials 4 --name pipeline-smoke
    python -m jnana_bench.run --agent llm_agent      --split smoke --trials 4 --name baseline-smoke
    python -m jnana_bench.run --agent jnana_pipeline --split dev   --trials 4 --name pipeline-dev

Models are never defaulted: pick them on purpose.

    BENCH_AGENT_MODEL   the model under test, LiteLLM name, e.g. gemini/gemini-flash-lite-latest
    BENCH_USER_MODEL    the simulated user (use a stronger model than the agent)
    BENCH_JUDGE_MODEL   the LLM judge for the semantic rules; must differ from the agent model.
                        Without it the code-only rules still run and the judged ones are UNSCORED.

The `jnana_pipeline` agent generates with the PRODUCT's own settings (LLM_PROVIDER and
LLM_MODEL, defaulting to the model named in --llm-agent), so set LLM_PROVIDER=gemini too.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import jnana_bench
from jnana_bench import corpus

BENCH_DIR = jnana_bench.BENCH_DIR
RESULTS_DIR = BENCH_DIR / "results"


def git(*args: str) -> str:
    try:
        return subprocess.check_output(["git", *args], cwd=corpus.REPO_ROOT, text=True).strip()
    except Exception:
        return "unknown"


def judge_warnings(args: argparse.Namespace) -> list[str]:
    from jnana_bench import judge

    warnings = []
    if args.no_judge:
        return ["--no-judge: judged rules will be UNSCORED, so no run can be a full pass. Code-only rule rates are still reported."]
    try:
        model = judge.judge_model()
    except judge.JudgeUnavailable as error:
        return [f"No judge ({error}) Judged rules will be UNSCORED; code-only rules still run."]
    for prefix, key in (("gemini/", "GEMINI_API_KEY"), ("anthropic/", "ANTHROPIC_API_KEY"), ("openai/", "OPENAI_API_KEY")):
        if model.startswith(prefix) and not os.getenv(key):
            warnings.append(f"The judge is {model} but {key} is not set; judged rules will be UNSCORED.")
    return warnings


def preflight(args: argparse.Namespace) -> list[str]:
    problems = []
    from jnana_bench import tau2_data

    try:
        tau2_data.ensure()
    except RuntimeError as error:
        problems.append(f"tau2 data is missing and could not be fetched: {error}")
    for flag, env in (("--llm-agent", "BENCH_AGENT_MODEL"), ("--llm-user", "BENCH_USER_MODEL")):
        if not getattr(args, flag[2:].replace("-", "_")):
            problems.append(f"{flag} (or {env}) is not set")
    models = " ".join([args.llm_agent or "", args.llm_user or ""])
    if "gemini/" in models and not os.getenv("GEMINI_API_KEY"):
        problems.append("GEMINI_API_KEY is not set")
    if "anthropic/" in models and not os.getenv("ANTHROPIC_API_KEY"):
        problems.append("ANTHROPIC_API_KEY is not set")
    if args.agent == "jnana_pipeline" and corpus.rag.CHAT_PROVIDER == "ollama" and "gemini/" in (args.llm_agent or ""):
        problems.append("LLM_PROVIDER is 'ollama' but the agent model is Gemini: set LLM_PROVIDER=gemini")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--agent", choices=["jnana_pipeline", "llm_agent"], required=True)
    parser.add_argument("--split", default="smoke", help="smoke | base | category_<name>")
    parser.add_argument("--task-ids", nargs="*", help="run only these task ids")
    parser.add_argument("--trials", type=int, default=4, help="k for pass^k needs trials >= k")
    parser.add_argument("--llm-agent", default=os.getenv("BENCH_AGENT_MODEL"))
    parser.add_argument("--llm-user", default=os.getenv("BENCH_USER_MODEL"))
    parser.add_argument("--max-steps", type=int, default=30)
    parser.add_argument("--concurrency", type=int, default=3)
    parser.add_argument("--seed", type=int, default=300)
    parser.add_argument("--name", help="results folder name; default is derived")
    parser.add_argument("--no-judge", action="store_true", help="grade with the code-only rules; judged rules stay UNSCORED")
    args = parser.parse_args(argv)

    problems = preflight(args)
    if problems:
        print("Cannot start:\n  - " + "\n  - ".join(problems), file=sys.stderr)
        return 2

    for line in judge_warnings(args):
        print(f"WARNING: {line}", file=sys.stderr)
    if args.split in {"held_out", "base"}:
        print("NOTE: the held-out tasks are for the final report. If you read their failures and then fix Jnana "
              "against them, they stop being held out. Develop on --split dev.", file=sys.stderr)

    jnana_bench.register_all()
    from tau2.data_model.semantic_communication import CommunicateScorer, CommunicateScoring
    from tau2.data_model.simulation import TextRunConfig
    from tau2.evaluator.evaluator import EvaluationType
    from tau2.runner.batch import run_tasks

    from jnana_bench import report
    from jnana_bench.domain.environment import get_tasks

    tasks = get_tasks(args.split)
    if args.task_ids:
        tasks = [task for task in tasks if task.id in set(args.task_ids)]
    if not tasks:
        print("no tasks selected", file=sys.stderr)
        return 2

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    out_dir = RESULTS_DIR / (args.name or f"{args.agent}-{args.split}-{stamp}")
    out_dir.mkdir(parents=True, exist_ok=True)
    os.environ["BENCH_AGENT_MODEL"] = args.llm_agent

    backend = corpus.rag.LOCAL_EMBED_BACKEND
    if backend == "hashing":
        print("WARNING: LOCAL_EMBED_BACKEND=hashing. Retrieval here is a crude lexical stand-in, not the product's "
              "retriever. Treat this run as a wiring check, not a result.", file=sys.stderr)

    config = TextRunConfig(
        domain="jnana",
        agent=args.agent,
        user="user_simulator",
        llm_agent=args.llm_agent,
        llm_user=args.llm_user,
        task_ids=[task.id for task in tasks],
        num_trials=args.trials,
        max_steps=args.max_steps,
        max_concurrency=args.concurrency,
        seed=args.seed,
        communicate_scoring=CommunicateScoring(scorer=CommunicateScorer.SUBSTRING),
    )
    meta = {
        "started": stamp,
        "agent": args.agent,
        "split": args.split,
        "tasks": len(tasks),
        "trials": args.trials,
        "llm_agent": args.llm_agent,
        "llm_user": args.llm_user,
        "judge": os.getenv("BENCH_JUDGE_MODEL"),
        "product_provider": corpus.rag.CHAT_PROVIDER,
        "product_model": corpus.rag.CHAT_MODEL,
        "embedding_backend": backend,
        "retrieval_method": "hybrid",
        "repo_commit": git("rev-parse", "HEAD"),
        "repo_dirty": bool(git("status", "--porcelain")),
        "tau2_commit": "pinned in requirements.txt",
        "label": "tau-bench-style evaluation of Jnana; not an official tau-bench score",
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    results = run_tasks(
        config,
        tasks,
        save_path=out_dir / "results.json",
        evaluation_type=EvaluationType.ALL,
        console_display=False,
    )
    for name, path in report.write_reports(results, out_dir, meta, use_judge=not args.no_judge).items():
        print(f"{name}: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
