"""Offline tests for the τ-bench-style conversation benchmark (eval/tau/). No LLM, no index."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "eval" / "tau"))

import pytest

import run as bench
from citations import parse_citations
from env import STOP, ScriptedUser
from grade import grade_trial
from reliability import pass_hat_k


# ---- citations: the same variants web/src/lib/citations.ts accepts ----------------

def keys(text):
    return [(c.chapter, c.first, c.last, c.commentator) for c in parse_citations(text)]


def test_plain_citation():
    assert keys("Act without attachment (2.47, Shankara).") == [(2, 47, 47, "sankar")]


def test_variants():
    assert keys("(2.47-48, Shankara)") == [(2, 47, 48, "sankar")]
    assert keys("(2.47, Shankara and Sivananda)") == [(2, 47, 47, "sankar"), (2, 47, 47, "siva")]
    assert keys("(2.47, Shankara; 18.66, Ramanuja)") == [(2, 47, 47, "sankar"), (18, 66, 66, "raman")]
    assert keys("[BG2.47 | Shankara]") == [(2, 47, 47, "sankar")]
    assert keys("(Swami Sivananda, 6.35)") == [(6, 35, 35, "siva")]
    assert keys("(2.47)") == [(2, 47, 47, None)]
    assert keys("[BG2.47::raman]") == [(2, 47, 47, "raman")]


def test_unknown_name_is_verse_only_and_prose_is_ignored():
    assert keys("(2.47, Krishna)") == [(2, 47, 47, None)]
    assert keys("Sleep (about 8 hours) and eat (see below).") == []


# ---- grading ----------------------------------------------------------------------

TASK = {
    "id": "x",
    "expect": {
        "must_cite": [["BG18.66"]],
        "must_attribute": [{"verses": ["BG18.66"], "commentator": "sankar"}],
    },
}


def test_pass_when_cited_grounded_and_attributed():
    turns = [{"user": "q", "answer": "Surrender (18.66, Shankara).", "sources": [["BG18.66", "sankar"]]}]
    grade = grade_trial(TASK, turns, user_stopped=True)
    assert grade["reward"] == 1 and grade["retrieved"]


def test_citation_of_unretrieved_source_is_ungrounded():
    turns = [{"user": "q", "answer": "(18.66, Shankara) and (2.47, Ramanuja)", "sources": [["BG18.66", "sankar"]]}]
    grade = grade_trial(TASK, turns, user_stopped=True)
    assert grade["reward"] == 0 and not grade["grounded"]
    assert grade["ungrounded"] == ["(2.47, Ramanuja)"]


def test_wrong_commentator_is_ungrounded_and_unattributed():
    turns = [{"user": "q", "answer": "(18.66, Shankara)", "sources": [["BG18.66", "raman"]]}]
    grade = grade_trial(TASK, turns, user_stopped=True)
    assert not grade["grounded"] and grade["attributed"]  # attributed, but to a passage it never saw


def test_earlier_turn_sources_still_ground_a_citation():
    turns = [
        {"user": "a", "answer": "x", "sources": [["BG18.66", "sankar"]]},
        {"user": "b", "answer": "As before (18.66, Shankara).", "sources": [["BG2.47", "raman"]]},
    ]
    assert grade_trial(TASK, turns, user_stopped=False)["reward"] == 1


def test_retrieved_but_not_cited_separates_generation_from_retrieval():
    turns = [{"user": "q", "answer": "No citations here.", "sources": [["BG18.66", "sankar"]]}]
    grade = grade_trial(TASK, turns, user_stopped=True)
    assert grade["retrieved"] and not grade["must_cite"] and grade["reward"] == 0


# ---- the conversation loop, with fakes ---------------------------------------------

class EchoAgent:
    """Cites whatever it is told to, from a fixed source list."""

    model = "fake"

    def __init__(self, answers):
        self.answers = list(answers)

    def respond(self, history, message):
        return self.answers.pop(0), [["BG18.66", "sankar"], ["BG18.66", "raman"]]


def test_scripted_user_replays_then_stops():
    task = {"scripted_turns": ["one", "two"]}
    user = ScriptedUser()
    assert user.next_message(task, []) == "one"
    assert user.next_message(task, [{"role": "user", "content": "one"}, {"role": "assistant", "content": "a"}]) == "two"
    history = [{"role": r, "content": c} for r, c in [("user", "1"), ("assistant", "a"), ("user", "2"), ("assistant", "b")]]
    assert user.next_message(task, history) == STOP


def test_run_trial_end_to_end_with_fakes():
    task = {**TASK, "scripted_turns": ["What is 18.66?", "And Shankara?"], "max_turns": 4}
    agent = EchoAgent(["It says surrender (18.66).", "Shankara: knowledge (18.66, Shankara)."])
    trajectory = bench.run_trial(task, 0, agent, ScriptedUser())
    assert trajectory["error"] is None
    assert len(trajectory["turns"]) == 2
    assert trajectory["grade"]["reward"] == 1 and trajectory["grade"]["user_stopped"]


def test_crash_fails_the_trial_and_is_reported():
    class Broken:
        model = "broken"

        def respond(self, history, message):
            raise RuntimeError("boom")

    trajectory = bench.run_trial({**TASK, "scripted_turns": ["q"]}, 0, Broken(), ScriptedUser())
    assert trajectory["grade"]["reward"] == 0 and "boom" in trajectory["error"]


# ---- the task file ----------------------------------------------------------------

def test_tasks_are_well_formed_and_reference_real_passages():
    sys.path.insert(0, str(ROOT / "src"))
    import embeddings as rag

    corpus = {(d.metadata["_id"], d.metadata["commentator"]) for d in rag.load_documents()}
    verses = {verse for verse, _ in corpus}
    tasks = bench.load_tasks()
    assert len({t["id"] for t in tasks}) == len(tasks)
    for task in tasks:
        assert task["instruction"] and task["scripted_turns"], task["id"]
        assert len(task["scripted_turns"]) <= task["max_turns"], task["id"]
        for group in task["expect"]["must_cite"]:
            assert set(group) <= verses, (task["id"], set(group) - verses)
        for rule in task["expect"].get("must_attribute", []):
            assert any((verse, rule["commentator"]) in corpus for verse in rule["verses"]), (task["id"], rule)


# ---- pass^k: a spec check for the hand-written metric ----------------------------

def test_pass_hat_k_matches_spec():
    try:
        pass_hat_k(1, 1, 1)
    except NotImplementedError:
        pytest.skip("pass_hat_k is still a stub (eval/tau/reliability.py)")
    assert pass_hat_k(4, 4, 4) == 1.0
    assert pass_hat_k(3, 4, 2) == pytest.approx(0.5)
    assert pass_hat_k(2, 4, 3) == 0.0
    assert pass_hat_k(3, 4, 1) == pytest.approx(0.75)
    assert pass_hat_k(2, 4, 0) == 1.0
    with pytest.raises(ValueError):
        pass_hat_k(2, 3, 4)


def test_score_leaves_pass_k_blank_while_stubbed_and_counts_diagnostics():
    grade = {"reward": 1, "grounded": True, "must_cite": True, "attributed": True, "retrieved": True, "user_stopped": True}
    trajectories = [{"task_id": "a", "error": None, "grade": grade}] * 2
    result = bench.score(trajectories, trials=2, max_k=2)
    assert result["successes"] == {"a": 2} and result["grounded"] == 1.0
    try:
        pass_hat_k(1, 1, 1)
    except NotImplementedError:
        assert result["pass_k"] == {1: None, 2: None}
    else:
        assert result["pass_k"] == {1: 1.0, 2: 1.0}
