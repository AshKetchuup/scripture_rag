"""Read a finished simulation the way a grader needs to.

This is extraction, not judgement: it answers "what did the assistant say, what had it
been shown, and what does that text cite?". Whether any of that is GOOD is `graders.py`.

If you disagree with how a citation is parsed (ranges, brackets, a bare "2.47"), change
`parse_citations` here and every grader follows.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from tau2.data_model.message import AssistantMessage, ToolMessage, UserMessage
from tau2.data_model.simulation import SimulationRun

from jnana_bench import corpus


@dataclass(frozen=True)
class Citation:
    verse_id: str  # "BG2.47"
    commentator_key: str | None  # "sankar", or None if the citation names no (known) commentator
    raw: str


@dataclass
class Retrieved:
    verse_id: str
    commentator_key: str
    tool: str  # which tool surfaced it


@dataclass
class ToolUse:
    name: str
    arguments: dict
    ok: bool
    output: str


@dataclass
class Answer:
    index: int  # 0 for the first assistant reply to the user, 1 for the second, ...
    user_message: str  # the user turn this answers
    text: str
    retrieved_before: list[Retrieved] = field(default_factory=list)  # EVERYTHING shown so far in the conversation
    retrieved_for_this_turn: list[Retrieved] = field(default_factory=list)
    tool_uses: list[ToolUse] = field(default_factory=list)  # tool calls made for this turn


# "(2.47, Shankara)", "(2.47-49, Shankara and Ramanuja)", "(BG2.47, Shankara)", "[BG2.47 | Shankara]"
_CITATION = re.compile(
    r"[(\[]\s*(?:BG\s*)?(\d{1,2})\.(\d{1,3})(?:\s*[-–]\s*(\d{1,3}))?\s*[,|;]\s*([^()\[\]]{1,80}?)\s*[)\]]",
    re.IGNORECASE,
)
_SPLIT = re.compile(r"\s*(?:,|;|&|\band\b)\s*", re.IGNORECASE)


def parse_citations(text: str) -> list[Citation]:
    """Every (verse, commentator) pair cited in `text`. A range (2.47-49) yields one citation per verse;
    several commentators in one parenthesis yield one citation each."""
    out: list[Citation] = []
    aliases = corpus.retrieval.COMMENTATOR_ALIASES
    for match in _CITATION.finditer(text):
        chapter, first, last, names = match.group(1), int(match.group(2)), match.group(3), match.group(4)
        verses = range(first, (int(last) if last and int(last) >= first else first) + 1)
        keys = [aliases.get(part.strip().lower()) for part in _SPLIT.split(names) if part.strip()] or [None]
        for verse in verses:
            for key in keys:
                out.append(Citation(f"BG{int(chapter)}.{verse}", key, match.group(0)))
    return out


def first_sentence(text: str) -> str:
    text = text.strip()
    match = re.search(r"(?<=[.!?])\s+", text)
    return text[: match.start()] if match else text


def _retrieved_from(tool: str, message: ToolMessage) -> list[Retrieved]:
    if message.error or not message.content:
        return []
    try:
        data = json.loads(message.content)
    except json.JSONDecodeError:
        return []
    if not isinstance(data, list):
        return []
    return [
        Retrieved(item["verse_id"], item["commentator_key"], tool)
        for item in data
        if isinstance(item, dict) and "verse_id" in item and "commentator_key" in item
    ]


def answers(run: SimulationRun) -> list[Answer]:
    """One entry per assistant text reply to a user message (the canned opener is skipped).
    Tool calls and their results are folded into the turn they served."""
    out: list[Answer] = []
    seen: list[Retrieved] = []
    last_user = ""
    turn_tools: list[ToolUse] = []
    turn_retrieved: list[Retrieved] = []
    pending: dict[str, tuple[str, dict]] = {}

    for message in run.messages:
        if isinstance(message, UserMessage):
            if message.content:
                last_user = message.content
            turn_tools, turn_retrieved = [], []
        elif isinstance(message, AssistantMessage):
            for call in message.tool_calls or []:
                pending[call.id] = (call.name, dict(call.arguments or {}))
            # The orchestrator's canned opener ("Hi! How can I help you today?") comes before any
            # user message. It is not the assistant under test answering anything.
            if message.content and not message.tool_calls and last_user:
                out.append(
                    Answer(
                        index=len(out),
                        user_message=last_user,
                        text=message.content,
                        retrieved_before=list(seen),
                        retrieved_for_this_turn=list(turn_retrieved),
                        tool_uses=list(turn_tools),
                    )
                )
        elif isinstance(message, ToolMessage):
            name, arguments = pending.pop(message.id, ("?", {}))
            turn_tools.append(ToolUse(name, arguments, not message.error, message.content or ""))
            got = _retrieved_from(name, message)
            turn_retrieved.extend(got)
            seen.extend(got)
    return out


def transcript(run: SimulationRun, width: int = 0) -> str:
    """Plain-text conversation for reports. Tool results are summarised, not dumped."""
    lines = []
    for message in run.messages:
        if isinstance(message, UserMessage):
            lines.append(f"USER: {message.content}")
        elif isinstance(message, AssistantMessage):
            for call in message.tool_calls or []:
                lines.append(f"  [tool call] {call.name}({json.dumps(call.arguments, ensure_ascii=False)[:200]})")
            if message.content:
                lines.append(f"ASSISTANT: {message.content}")
        elif isinstance(message, ToolMessage):
            got = _retrieved_from("", message)
            summary = ", ".join(f"{r.verse_id}/{r.commentator_key}" for r in got) if got else (message.content or "")[:160]
            lines.append(f"  [tool {'error' if message.error else 'result'}] {summary}")
    return "\n".join(lines)
