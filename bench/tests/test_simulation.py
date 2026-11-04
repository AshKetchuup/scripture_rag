"""Wiring tests: tau2's real orchestrator, our domain, our pipeline agent, a SCRIPTED user and a
STUBBED generator. No network. These show the plumbing carries a conversation end to end and
that the trajectory holds what the graders need. They are not results about Jnana."""

import functools

import pytest

from tau2.data_model.simulation import TerminationReason, TextRunConfig
from tau2.data_model.semantic_communication import CommunicateScorer, CommunicateScoring
from tau2.runner.batch import run_single_task

from jnana_bench import corpus
from jnana_bench.domain.environment import get_tasks
from jnana_bench.trajectory import answers, parse_citations, transcript
from tests.scripted import ScriptedUser


@pytest.fixture
def stub_generator(monkeypatch):
    """Answer by citing the first passage it was handed, so the citation is supported by construction."""
    calls = []

    def fake(history, query, hits, model=None):
        calls.append({"history": list(history), "query": query, "hits": hits, "model": model})
        top = hits[0]["meta"]
        yield f"Stub answer. ({top['_id'].removeprefix('BG')}, {corpus.rag.commentator_name(top['commentator'])})"

    monkeypatch.setattr(corpus.rag, "generate_chat_answer_stream", fake)
    return calls


def simulate(task_id: str, script: list[str]):
    ScriptedUser.SCRIPT = script
    task = next(t for t in get_tasks() if t.id == task_id)
    config = TextRunConfig(
        domain="jnana", agent="jnana_pipeline", user="scripted_user", llm_agent="stub/model", llm_user="stub",
        max_steps=20, communicate_scoring=CommunicateScoring(scorer=CommunicateScorer.SUBSTRING),
    )
    return run_single_task(config, task, seed=1)


def test_one_turn_conversation_carries_retrieval_into_the_trajectory(stub_generator):
    run = simulate("golden_10", ["What does Ramanuja emphasize in his commentary on 2.47?"])

    assert run.termination_reason is TerminationReason.USER_STOP
    (answer,) = answers(run)
    assert answer.tool_uses and answer.tool_uses[0].name == "search_passages" and answer.tool_uses[0].ok
    assert answer.retrieved_for_this_turn, "the passages the model saw must be in the trajectory"
    assert {(r.verse_id, r.commentator_key) for r in answer.retrieved_for_this_turn} == {("BG2.47", "raman")}
    (citation,) = parse_citations(answer.text)
    assert (citation.verse_id, citation.commentator_key) == ("BG2.47", "raman")
    # The generator received exactly the retrieved passages, in the product's format.
    assert [h["meta"]["_id"] for h in stub_generator[0]["hits"]] == ["BG2.47"]
    assert stub_generator[0]["model"] == "model"  # 'stub/model' -> provider prefix stripped


def test_follow_up_inherits_the_verse_and_switches_commentator(stub_generator):
    run = simulate("fu_01", ["What does verse 2.47 say?", "And what does Sivananda add on that verse?"])

    first, second = answers(run)
    assert {r.verse_id for r in first.retrieved_for_this_turn} == {"BG2.47"}
    assert {(r.verse_id, r.commentator_key) for r in second.retrieved_for_this_turn} == {("BG2.47", "siva")}
    # What was shown earlier stays visible to a grader judging the second answer's citations.
    assert len(second.retrieved_before) >= len(first.retrieved_for_this_turn)
    # The product's generator got the first exchange as history.
    assert [turn["role"] for turn in stub_generator[1]["history"]] == ["user", "assistant"]


def test_a_failed_search_raises_instead_of_answering_without_sources(stub_generator, monkeypatch):
    """If retrieval is down, answering from nothing would look like a model failure. It must be loud."""
    from jnana_bench.agents import AgentError
    from jnana_bench.domain.tools import JnanaTools

    original = JnanaTools.search_passages

    @functools.wraps(original)  # keeps the tool marker, signature and docstring the framework reads
    def broken(self, *args, **kwargs):
        raise ValueError("index unavailable")

    monkeypatch.setattr(JnanaTools, "search_passages", broken)
    with pytest.raises(AgentError, match="index unavailable"):
        simulate("golden_01", ["How should one act toward the results of one's actions?"])
    assert not stub_generator, "the generator must not have been called without retrieved passages"


def test_the_canned_opener_is_not_part_of_the_conversation(stub_generator):
    run = simulate("golden_10", ["What does Ramanuja emphasize in his commentary on 2.47?"])
    assert run.messages[0].content.startswith("Hi!")  # tau2's opener is in the record...
    assert all(a.user_message for a in answers(run))  # ...but never graded as an answer
    assert stub_generator[0]["history"] == []  # ...and the product never saw it


def test_transcript_is_readable(stub_generator):
    run = simulate("golden_10", ["What does Ramanuja emphasize in his commentary on 2.47?"])
    text = transcript(run)
    assert "USER:" in text and "[tool call] search_passages" in text and "ASSISTANT: Stub answer." in text


def test_batch_runner_saves_results_that_the_report_can_reload(stub_generator, tmp_path):
    """run_tasks (concurrency, trials, saving) -> Results.load -> report, on real framework objects."""
    from tau2.data_model.simulation import Results
    from tau2.evaluator.evaluator import EvaluationType
    from tau2.runner.batch import run_tasks

    from jnana_bench import report

    ScriptedUser.SCRIPT = ["What does Ramanuja emphasize in his commentary on 2.47?"]
    tasks = [t for t in get_tasks() if t.id in {"golden_10", "golden_02"}]
    config = TextRunConfig(
        domain="jnana", agent="jnana_pipeline", user="scripted_user", llm_agent="stub/model", llm_user="stub",
        num_trials=2, max_concurrency=1, max_steps=20,
        communicate_scoring=CommunicateScoring(scorer=CommunicateScorer.SUBSTRING),
        task_ids=[t.id for t in tasks],
    )
    results = run_tasks(config, tasks, save_path=tmp_path / "results.json",
                        evaluation_type=EvaluationType.ALL, console_display=False)
    assert len(results.simulations) == 4 and {s.trial for s in results.simulations} == {0, 1}

    reloaded = Results.load(tmp_path / "results.json")
    assert report.main([str(tmp_path / "results.json")]) == 0
    assert len(reloaded.simulations) == 4
    summary = (tmp_path / "summary.csv").read_text().splitlines()
    assert summary[0].endswith("pass^1,pass^2")
    # Both tasks got the same scripted question (about Ramanuja on 2.47). golden_10 is that question, so its code
    # checks pass but it still needs a judge for faithfulness: unscored. golden_02 asked about 18.66 and was
    # answered about 2.47: scored, and failed. No judge is configured here, so nothing can be a full pass.
    assert summary[1].startswith("ALL,2,4,2,0,0,2,0.0000,")
