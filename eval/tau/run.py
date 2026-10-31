"""
Jnana conversation benchmark, after Sierra's τ-bench: run every task k times, report pass^k.

    python eval/tau/run.py                         # simulated users, 4 trials per task
    python eval/tau/run.py --user scripted         # replay scripted turns, no user LLM
    python eval/tau/run.py --tasks t01,t06 --trials 2 --label "prompt v3"
    python eval/tau/run.py --workers 4             # parallel trials (watch Gemini rate limits)

Needs GEMINI_API_KEY (it is end to end: generation is what gets graded) and a built
index (python src/embeddings.py). Unlike eval/run.py this is NOT a CI check: each trial
is several LLM calls, and the result is meant to vary run to run, which is the point.

Writes:
    eval/tau/runs/<run_id>/trajectories.jsonl   every conversation + its grade, for reading failures
    eval/tau/results.csv                        one row per run (pass^1..pass^k, diagnostics)

How it maps onto τ-bench, and what each column means: eval/tau/README.md.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

TAU_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TAU_DIR))

from env import STOP  # noqa: E402
from grade import grade_trial  # noqa: E402
from reliability import pass_hat_k  # noqa: E402

TASKS_PATH = TAU_DIR / "tasks.jsonl"
RESULTS_PATH = TAU_DIR / "results.csv"
RUNS_DIR = TAU_DIR / "runs"
MAX_K_COLUMNS = 4  # results.csv always has pass^1..pass^4 so rows line up across runs


def load_tasks(path: Path = TASKS_PATH, only: set[str] | None = None) -> list[dict]:
    with open(path, encoding="utf-8") as handle:
        tasks = [json.loads(line) for line in handle if line.strip()]
    return [task for task in tasks if not only or task["id"] in only]


def with_retries(fn, *args, attempts: int = 4):
    """Rate limits are infrastructure, not agent failures: back off and try again."""
    for attempt in range(attempts):
        try:
            return fn(*args)
        except Exception as exc:  # noqa: BLE001
            retryable = "429" in str(exc) or "rate limit" in str(exc).lower() or "503" in str(exc)
            if not retryable or attempt == attempts - 1:
                raise
            time.sleep(2 ** (attempt + 1))
    raise AssertionError("unreachable")


def run_trial(task: dict, trial: int, agent, user) -> dict:
    """One conversation: user speaks, Jnana answers, until STOP or max_turns."""
    history: list[dict] = []
    turns: list[dict] = []
    user_stopped = False
    error = None
    try:
        for _ in range(task.get("max_turns", 4)):
            message = with_retries(user.next_message, task, history)
            if not message or STOP in message:
                user_stopped = True
                break
            answer, sources = with_retries(agent.respond, history, message)
            turns.append({"user": message, "answer": answer, "sources": sources})
            history += [{"role": "user", "content": message}, {"role": "assistant", "content": answer}]
    except Exception as exc:  # noqa: BLE001  (a crash fails the trial, like τ-bench, but is reported apart)
        error = f"{type(exc).__name__}: {exc}"

    grade = grade_trial(task, turns, user_stopped)
    if error:
        grade["reward"] = 0
    return {
        "task_id": task["id"],
        "category": task.get("category", "uncategorized"),
        "trial": trial,
        "error": error,
        "grade": grade,
        "turns": turns,
    }


def score(trajectories: list[dict], trials: int, max_k: int) -> dict:
    """Per-task success counts -> benchmark pass^k (mean over tasks), plus diagnostics."""
    by_task: dict[str, list[dict]] = defaultdict(list)
    for trajectory in trajectories:
        by_task[trajectory["task_id"]].append(trajectory)

    successes = {task_id: sum(t["grade"]["reward"] for t in runs) for task_id, runs in by_task.items()}
    pass_k: dict[int, float | None] = {}
    for k in range(1, max_k + 1):
        try:
            values = [pass_hat_k(successes[task_id], trials, k) for task_id in by_task]
            pass_k[k] = sum(values) / len(values)
        except NotImplementedError:
            pass_k[k] = None

    def rate(key: str) -> float:
        return sum(1 for t in trajectories if t["grade"][key]) / len(trajectories)

    return {
        "successes": successes,
        "pass_k": pass_k,
        "grounded": rate("grounded"),
        "must_cite": rate("must_cite"),
        "attributed": rate("attributed"),
        "retrieved": rate("retrieved"),
        "user_stopped": rate("user_stopped"),
        "errors": sum(1 for t in trajectories if t["error"]),
    }


def append_result(row: dict) -> None:
    is_new = not RESULTS_PATH.exists()
    with open(RESULTS_PATH, "a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(row))
        if is_new:
            writer.writeheader()
        writer.writerow(row)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=4, help="runs per task (n); pass^k is reported for k=1..n")
    parser.add_argument("--user", choices=["sim", "scripted"], default="sim")
    parser.add_argument("--user-model", default=None, help="Gemini model playing the user (default: LLM_MODEL)")
    parser.add_argument("--tasks", default="", help="comma-separated task ids (default: all)")
    parser.add_argument("--workers", type=int, default=1, help="trials run in parallel")
    parser.add_argument("--label", default="", help="free-text note for this run")
    args = parser.parse_args()

    from env import JnanaAgent, ScriptedUser, SimulatedUser

    tasks = load_tasks(only={t.strip() for t in args.tasks.split(",") if t.strip()} or None)
    if not tasks:
        raise SystemExit("no tasks matched --tasks")
    agent = JnanaAgent()
    user = ScriptedUser() if args.user == "scripted" else SimulatedUser(model=args.user_model)
    max_k = min(args.trials, MAX_K_COLUMNS)

    jobs = [(task, trial) for task in tasks for trial in range(args.trials)]
    print(f"{len(tasks)} tasks x {args.trials} trials = {len(jobs)} conversations "
          f"(agent {agent.model}, user {user.model})")
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        trajectories = []
        for done, trajectory in enumerate(pool.map(lambda job: run_trial(job[0], job[1], agent, user), jobs), 1):
            trajectories.append(trajectory)
            mark = "pass" if trajectory["grade"]["reward"] else ("ERROR" if trajectory["error"] else "fail")
            print(f"  [{done}/{len(jobs)}] {trajectory['task_id']} trial {trajectory['trial']}: {mark}")

    result = score(trajectories, args.trials, max_k)

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_id = f"{stamp}_{args.user}_n{args.trials}"
    run_dir = RUNS_DIR / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    with open(run_dir / "trajectories.jsonl", "w", encoding="utf-8") as handle:
        for trajectory in trajectories:
            handle.write(json.dumps(trajectory, ensure_ascii=False) + "\n")

    print(f"\n=== Jnana conversation bench | {len(tasks)} tasks | {args.trials} trials | user={args.user} ===")
    for k, value in result["pass_k"].items():
        print(f"pass^{k}: {'(stub)' if value is None else f'{value:.3f}'}")
    if None in result["pass_k"].values():
        print("[pass^k is blank until eval/tau/reliability.py:pass_hat_k is implemented]")
    print(f"grounded {result['grounded']:.2f} | must_cite {result['must_cite']:.2f} | "
          f"attributed {result['attributed']:.2f} | retrieved {result['retrieved']:.2f} | "
          f"user_stopped {result['user_stopped']:.2f} | errors {result['errors']}")

    print("by category (successes / trials):")
    by_category: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for task in tasks:
        by_category[task.get("category", "uncategorized")][0] += result["successes"].get(task["id"], 0)
        by_category[task.get("category", "uncategorized")][1] += args.trials
    for category, (passed, total) in sorted(by_category.items()):
        print(f"  {category:24} {passed}/{total}")
    flaky = [task_id for task_id, c in result["successes"].items() if 0 < c < args.trials]
    if flaky:
        print(f"flaky (passed some trials, not all): {', '.join(sorted(flaky))}  <- pass^k is about these")

    append_result(
        {
            "run_id": run_id,
            "date": datetime.now().isoformat(timespec="seconds"),
            "user": args.user,
            "user_model": user.model,
            "agent_model": agent.model,
            "n_tasks": len(tasks),
            "trials": args.trials,
            **{
                f"pass^{k}": "" if result["pass_k"].get(k) is None else round(result["pass_k"][k], 4)
                for k in range(1, MAX_K_COLUMNS + 1)
            },
            "grounded": round(result["grounded"], 4),
            "must_cite": round(result["must_cite"], 4),
            "attributed": round(result["attributed"], 4),
            "retrieved": round(result["retrieved"], 4),
            "user_stopped": round(result["user_stopped"], 4),
            "errors": result["errors"],
            "label": args.label,
        }
    )
    print(f"\ntrajectories -> {(run_dir / 'trajectories.jsonl').relative_to(TAU_DIR.parent.parent)}")
    print(f"appended row to {RESULTS_PATH.relative_to(TAU_DIR.parent.parent)}")


if __name__ == "__main__":
    main()
