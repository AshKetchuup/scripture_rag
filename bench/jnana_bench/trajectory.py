"""Read a finished simulation the way a grader needs to.

This is extraction, not judgement: it answers "what did the assistant say, what had it
been shown, and what does that text cite?". Whether any of that is GOOD is `graders.py`.

The citation format is the one the product's prompt asks for, `(chapter.verse, Commentator)`,
which is also what the web UI parses. A reply that cites in some other form has no
citations as far as this module is concerned, and the graders treat that as a failure to
follow the format, not as a missing parser.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from tau2.data_model.message import AssistantMessage, ToolMessage, UserMessage
from tau2.data_model.simulation import SimulationRun

from jnana_bench import corpus


# ---- citations --------------------------------------------------------------------------------
@dataclass(frozen=True)
class Citation:
    verse_id: str  # "BG2.47"
    commentator_key: str | None  # "sankar"; None if the citation names no commentator, or an unknown one
    raw: str  # the text it came from, e.g. "(2.47-49, Shankara)"
    unknown_name: str | None = None  # a commentator name that is not one of the five


@dataclass(frozen=True)
class CitationGroup:
    """One parenthesis, one commentator. A range such as (2.47-49, Shankara) is one group over three verses."""

    raw: str
    commentator_key: str | None
    unknown_name: str | None
    verse_ids: tuple[str, ...]


_REF = r"(?:BG\s*)?(\d{1,2})\.(\d{1,3})"
_CITATION = re.compile(
    rf"[(\[]\s*{_REF}(?:\s*[-–]\s*(\d{{1,3}}))?\s*(?:[,|;]\s*([^()\[\]]{{1,80}}?)\s*)?[)\]]",
    re.IGNORECASE,
)
_PART_SPLIT = re.compile(r"\s*(?:,|;|&|\band\b)\s*", re.IGNORECASE)
_BARE_REF = re.compile(rf"^{_REF}$", re.IGNORECASE)


def parse_citations(text: str) -> list[Citation]:
    """Every (verse, commentator) pair cited in `text`.

    - A range (2.47-49) yields one citation per verse.
    - Several commentators in one parenthesis yield one citation each.
    - `(2.47, 2.48)` is two verses and no commentator.
    - `(2.47)` is a verse with no commentator named.
    - A name that is not one of the five commentators is kept as `unknown_name`.
    """
    out: list[Citation] = []
    for match in _CITATION.finditer(text):
        chapter, first, last, names = match.group(1), int(match.group(2)), match.group(3), match.group(4)
        end = int(last) if last and int(last) >= first else first
        verses = [(int(chapter), verse) for verse in range(first, end + 1)]
        keys: list[tuple[str | None, str | None]] = []  # (key, unknown_name)
        for part in _PART_SPLIT.split(names or ""):
            part = part.strip()
            if not part:
                continue
            extra = _BARE_REF.match(part)
            if extra:
                verses.append((int(extra.group(1)), int(extra.group(2))))
                continue
            key = corpus.resolve_commentator(part)
            keys.append((key, None if key else part))
        for chapter_number, verse in verses:
            for key, unknown in keys or [(None, None)]:
                out.append(Citation(f"BG{chapter_number}.{verse}", key, match.group(0), unknown))
    return out


def citation_groups(text: str) -> list[CitationGroup]:
    grouped: dict[tuple, list[str]] = {}
    for citation in parse_citations(text):
        grouped.setdefault((citation.raw, citation.commentator_key, citation.unknown_name), []).append(citation.verse_id)
    return [CitationGroup(raw, key, unknown, tuple(dict.fromkeys(verses))) for (raw, key, unknown), verses in grouped.items()]


def first_sentence(text: str) -> str:
    text = text.strip()
    match = re.search(r"(?<=[.!?])\s+", text)
    return text[: match.start()] if match else text


# ---- thin passages ----------------------------------------------------------------------------
# 439 of the 3,576 chunks are not commentary: "See Comment under 4.9", "No commentary.",
# "Sri Ramanuja did not comment on this sloka". The retriever returns them like any other chunk.
_SANSKRIT_END = re.compile(r"\|\|\s*\d+-\d+\s*\|\|")
_THIN_PHRASE = re.compile(r"see (?:comment|commentary)|no commentary|did not comment", re.IGNORECASE)


def passage_body(text: str) -> str:
    """The chunk text after the verse header and the Sanskrit lines."""
    match = _SANSKRIT_END.search(text)
    return (text[match.end():] if match else text).strip()


def is_thin_passage(text: str) -> bool:
    body = passage_body(text)
    return len(body) < 160 and bool(_THIN_PHRASE.search(body))


# ---- what the assistant was shown, and what it said ------------------------------------------
@dataclass
class Retrieved:
    verse_id: str
    commentator_key: str
    tool: str  # which tool surfaced it
    thin: bool = False  # the chunk is a pointer or "no commentary", not commentary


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
        Retrieved(item["verse_id"], item["commentator_key"], tool, is_thin_passage(item.get("text", "")))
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


def user_messages(run: SimulationRun) -> list[str]:
    return [m.content for m in run.messages if isinstance(m, UserMessage) and m.content]


def dialogue(run: SimulationRun) -> list[tuple[str, str]]:
    """[(role, text)] for the user and the assistant only. Tool traffic and the canned opener are left out."""
    out: list[tuple[str, str]] = []
    started = False
    for message in run.messages:
        if isinstance(message, UserMessage) and message.content:
            started = True
            out.append(("user", message.content))
        elif isinstance(message, AssistantMessage) and message.content and not message.tool_calls and started:
            out.append(("assistant", message.content))
    return out


def dialogue_text(run: SimulationRun) -> str:
    return "\n\n".join(f"{role.upper()}: {text}" for role, text in dialogue(run))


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
            summary = ", ".join(f"{r.verse_id}/{r.commentator_key}{'*' if r.thin else ''}" for r in got) if got else (message.content or "")[:160]
            lines.append(f"  [tool {'error' if message.error else 'result'}] {summary}")
    return "\n".join(lines)
