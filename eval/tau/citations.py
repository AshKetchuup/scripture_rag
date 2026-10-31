"""
Parse the inline citations Jnana writes, so the benchmark can grade them.

Mirrors web/src/lib/citations.ts, which turns the same citations into links in the UI.
The prompt asks for `(chapter.verse, Commentator)`; models drift into a few variants and
all of these are accepted:

    (2.47, Shankara)                     (2.47-48, Shankara)
    (2.47, Shankara and Sivananda)       (2.47, Shankara; 18.66, Ramanuja)
    [BG2.47 | Shankara]                  (Shankara, 2.47)
    (2.47)                               [BG2.47::sankar]

The difference from the TypeScript version: the UI drops a citation that does not match a
retrieved source (it just stays plain text). The benchmark keeps it, because a citation of
something that was never retrieved is exactly what it is trying to catch. A name it does
not recognise ("(2.47, Krishna)") is kept as a verse-only citation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# What a model might call each commentator -> storage key. Same table as citations.ts.
ALIASES = {
    "shankara": "sankar",
    "shankaracharya": "sankar",
    "sankara": "sankar",
    "sankaracharya": "sankar",
    "ramanuja": "raman",
    "ramanujacharya": "raman",
    "prabhupada": "prabhu",
    "abhinavagupta": "abhinav",
    "abhinava": "abhinav",
    "sivananda": "siva",
    "shivananda": "siva",
}
HONORIFICS = re.compile(r"\b(swami|sri|shri|srila|adi|acharya)\b")

GROUP = re.compile(r"\(([^()]{3,160})\)|\[([^\[\]]{3,160})\]")
VERSE_FIRST = re.compile(
    r"^(?:BG\s*)?(\d{1,2})\.(\d{1,3})(?:\s*-\s*(\d{1,3}))?(?:\s*[,|]\s*(.+))?$", re.IGNORECASE
)
NAME_FIRST = re.compile(r"^(.+?)\s*[,|]\s*(?:BG\s*)?(\d{1,2})\.(\d{1,3})(?:\s*-\s*(\d{1,3}))?$", re.IGNORECASE)
CHUNK_ID = re.compile(r"^BG\s*(\d{1,2})\.(\d{1,3})::(\w+)$", re.IGNORECASE)
NAME_SPLIT = re.compile(r"\s*(?:,|&|\band\b|/)\s*", re.IGNORECASE)


@dataclass(frozen=True)
class Citation:
    chapter: int
    first: int
    last: int
    commentator: str | None  # storage key ("sankar"), or None for a verse-only citation
    raw: str

    @property
    def verse_ids(self) -> list[str]:
        """Every verse the citation covers, as corpus ids: (2.47-48) -> [BG2.47, BG2.48]."""
        return [f"BG{self.chapter}.{verse}" for verse in range(self.first, self.last + 1)]


def commentator_key(name: str) -> str | None:
    normalised = re.sub(r"[^a-z]", "", HONORIFICS.sub("", name.lower()))
    return ALIASES.get(normalised)


def _parse_clause(clause: str, raw: str) -> list[Citation]:
    clause = clause.strip()

    by_id = CHUNK_ID.match(clause)
    if by_id:
        chapter, verse = int(by_id.group(1)), int(by_id.group(2))
        return [Citation(chapter, verse, verse, by_id.group(3).lower(), raw)]

    verse_first = VERSE_FIRST.match(clause)
    name_first = None if verse_first else NAME_FIRST.match(clause)
    if verse_first:
        chapter, first = int(verse_first.group(1)), int(verse_first.group(2))
        last = int(verse_first.group(3)) if verse_first.group(3) else first
        names = verse_first.group(4)
    elif name_first:
        names = name_first.group(1)
        chapter, first = int(name_first.group(2)), int(name_first.group(3))
        last = int(name_first.group(4)) if name_first.group(4) else first
    else:
        return []
    if last < first:
        return []

    keys = [commentator_key(name) for name in NAME_SPLIT.split(names or "") if name]
    keys = [key for key in keys if key is not None]
    if not keys:
        return [Citation(chapter, first, last, None, raw)]
    return [Citation(chapter, first, last, key, raw) for key in keys]


def parse_citations(text: str) -> list[Citation]:
    """Every citation in an answer, in the order written."""
    found: list[Citation] = []
    for match in GROUP.finditer(text):
        inner = match.group(1) or match.group(2)
        for clause in re.split(r"\s*;\s*", inner):
            found.extend(_parse_clause(clause, match.group(0)))
    return found
