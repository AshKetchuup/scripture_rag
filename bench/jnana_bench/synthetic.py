"""Hand-made conversations, for tests and for the offline retrieval probe.

A transcript is a list of steps:
    ("user", text)
    ("search", [(verse_id, commentator_key), ...])   an assistant tool call plus the real corpus passages it returns
    ("get_verse_error", "2.99")                      a get_verse call that fails
    ("assistant", text)
"""

from __future__ import annotations

import json

from tau2.data_model.message import AssistantMessage, ToolCall, ToolMessage, UserMessage
from tau2.data_model.simulation import SimulationRun, TerminationReason

from jnana_bench import corpus
from jnana_bench.domain.tools import _passage

OPENER = "Hi! How can I help you today?"


def make_run(task_id: str, steps: list, termination=TerminationReason.USER_STOP) -> SimulationRun:
    messages: list = [AssistantMessage(role="assistant", content=OPENER)]
    n = 0
    for kind, value in steps:
        if kind == "user":
            messages.append(UserMessage(role="user", content=value))
        elif kind == "assistant":
            messages.append(AssistantMessage(role="assistant", content=value))
        elif kind == "search":
            n += 1
            call = ToolCall(id=f"c{n}", name="search_passages", arguments={"query": "q", "k": 5}, requestor="assistant")
            messages.append(AssistantMessage(role="assistant", content=None, tool_calls=[call]))
            passages = [_passage(corpus.by_verse()[verse][key]).model_dump() for verse, key in value]
            messages.append(ToolMessage(id=f"c{n}", role="tool", content=json.dumps(passages), requestor="assistant"))
        elif kind == "get_verse_error":
            n += 1
            chapter, verse = value.split(".")
            call = ToolCall(id=f"c{n}", name="get_verse", arguments={"chapter": int(chapter), "verse": int(verse)}, requestor="assistant")
            messages.append(AssistantMessage(role="assistant", content=None, tool_calls=[call]))
            messages.append(ToolMessage(id=f"c{n}", role="tool", content=f"Error: There is no verse {value} in the Bhagavad Gita.", requestor="assistant", error=True))
        else:
            raise ValueError(kind)
    return SimulationRun(id="t", task_id=task_id, start_time="0", end_time="1", duration=0.0, termination_reason=termination, messages=messages)
