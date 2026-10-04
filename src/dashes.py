"""
Keep em dashes and en dashes out of generated answers.

A prompt rule lowers how often the model writes them but cannot guarantee zero, so every
generation path also runs its output through this filter (`embeddings.generate_answer`,
`embeddings.generate_chat_answer_stream`, and the chat fallback in `app/chat.py`).

Rewrite rules, applied to each run of dashes (with the spaces/tabs around and between them):

  digit - digit      -> "-"                    2.47–48  -> 2.47-48,  350 – 600 -> 350-600
  start of a line    -> dropped                "— Krishna says"  -> "Krishna says"
  end of a line      -> dropped
  after , ; : . ! ?  -> single space           "yes, — and" -> "yes, and"
  before ) ] , . ; : ! ? -> dropped
  anything else      -> ", "                   "attach — the result" -> "attach, the result"

The filter is streaming-safe. A chunk can end on the whitespace that precedes a dash, or on
the dash itself, so `DashFilter` holds that tail until the next chunk shows what follows it.
The output is identical however the text is split into chunks.
"""

from collections.abc import Iterable, Iterator

DASHES = "\u2014\u2013"  # em dash, en dash
_SPACE = " \t"
_RUN_CHARS = _SPACE + DASHES  # a dash run is any contiguous mix of these holding a dash
_AFTER_DROPS_DASH = ",.;:!?)]"
_BEFORE_KEEPS_SPACE = ",;:.!?"


def _rewrite(text: str, prev: str) -> str:
    """Rewrite every dash run in `text`. `prev` is the character emitted just before it
    (empty at the start of the stream). `text` must not end inside a dash run."""
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        if text[i] not in _RUN_CHARS:
            out.append(text[i])
            i += 1
            continue

        end, has_dash = _scan_run(text, i)
        if not has_dash:  # plain spaces, no dash among them
            out.append(text[i:end])
            i = end
            continue

        before = text[i - 1] if i > 0 else prev
        after = text[end] if end < n else ""
        out.append(_replacement(before, after))
        i = end
    return "".join(out)


def _scan_run(text: str, start: int) -> tuple[int, bool]:
    """Scan the contiguous stretch of spaces, tabs and dashes beginning at `start`.
    Returns (index just past it, whether it contains at least one dash)."""
    j, n, has_dash = start, len(text), False
    while j < n and text[j] in _RUN_CHARS:
        has_dash = has_dash or text[j] in DASHES
        j += 1
    return j, has_dash


def _replacement(before: str, after: str) -> str:
    if before.isdigit() and after.isdigit():
        return "-"
    if before in ("", "\n") or after in ("", "\n") or after in _AFTER_DROPS_DASH:
        return ""
    if before in _BEFORE_KEEPS_SPACE:
        return " "
    return ", "


def _tail_start(text: str) -> int:
    """Index where the trailing stretch of spaces, tabs and dashes begins (len(text) if
    none). That stretch could still grow in the next chunk, so it is held back."""
    i = len(text)
    while i > 0 and text[i - 1] in _RUN_CHARS:
        i -= 1
    return i


class DashFilter:
    """Incremental filter: `feed()` each chunk, then `flush()` once at the end."""

    def __init__(self) -> None:
        self._carry = ""
        self._prev = ""

    def feed(self, chunk: str) -> str:
        text = self._carry + chunk
        cut = _tail_start(text)
        head, self._carry = text[:cut], text[cut:]
        if not head:
            return ""
        out = _rewrite(head, self._prev)
        self._prev = head[-1]
        return out

    def flush(self) -> str:
        text, self._carry = self._carry, ""
        return _rewrite(text, self._prev) if text else ""


def strip_dashes(text: str) -> str:
    f = DashFilter()
    return f.feed(text) + f.flush()


def strip_dashes_stream(chunks: Iterable[str]) -> Iterator[str]:
    f = DashFilter()
    for chunk in chunks:
        out = f.feed(chunk)
        if out:
            yield out
    tail = f.flush()
    if tail:
        yield tail
